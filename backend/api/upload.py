"""Document upload, listing, retrieval, and deletion endpoints."""

import logging
from pathlib import Path
import re
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.agents.extraction_agent import ExtractionAgent
from backend.api.access import document_scope, get_accessible_document
from backend.api.auth import check_rate_limit
from backend.auth.deps import get_current_user
from backend.config import Settings, get_settings
from backend.database import Document, RiskAssessment, User, get_db
from backend.guardrails.document_guard import (
    DocumentValidationError,
    resolve_contained_path,
    safe_delete_file,
    sanitize_filename,
    validate_uploaded_document,
)
from backend.ingestion.document_loader import (
    DocumentExtractionError,
    load_extracted_document,
)
from backend.schemas.report import (
    DeleteDocumentResponse,
    DocumentDetailResponse,
    DocumentSummary,
    UploadDocumentResponse,
)


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["Documents"])
_extraction_agent = ExtractionAgent()


def _generate_document_id() -> str:
    return f"DOC-{uuid4().hex[:16].upper()}"


_SAFE_TENANT_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


async def _read_upload_in_chunks(
    file: UploadFile, max_size_bytes: int, chunk_size: int = 65536
) -> bytes:
    """Read uploaded bytes incrementally and abort as soon as max_size_bytes is exceeded."""
    chunks: list[bytes] = []
    total_size = 0
    while True:
        chunk = await file.read(chunk_size)
        if not chunk:
            break
        total_size += len(chunk)
        if total_size > max_size_bytes:
            max_mb = max_size_bytes // (1024 * 1024)
            raise HTTPException(
                status_code=getattr(status, "HTTP_413_CONTENT_TOO_LARGE", 413),
                detail=f"File exceeds the maximum allowed upload size of {max_mb} MB.",
            )
        chunks.append(chunk)
    return b"".join(chunks)


@router.post(
    "/upload",
    response_model=UploadDocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_contract(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Validate, securely store, and extract location-referenced text from an uploaded PDF/DOCX."""
    check_rate_limit("upload", f"user:{current_user.id}", max_attempts=60, window_seconds=60.0)

    safe_name = sanitize_filename(file.filename)
    ext = Path(safe_name).suffix.lower()
    if ext not in {".pdf", ".docx"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Only PDF (.pdf) and Word (.docx) documents are allowed.",
        )

    raw_bytes = await _read_upload_in_chunks(file, settings.max_upload_size_bytes)

    tenant_id = (current_user.tenant_id or "default_tenant").strip()
    if not _SAFE_TENANT_RE.match(tenant_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid organization tenant identifier.",
        )

    def _validate_write_and_extract():
        validated = validate_uploaded_document(
            filename=file.filename,
            content=raw_bytes,
            max_size_bytes=settings.max_upload_size_bytes,
        )
        doc_id = _generate_document_id()
        s_filename = f"{doc_id}{validated.extension}"
        if tenant_id != "default_tenant":
            tenant_upload_dir = settings.upload_dir / tenant_id
            tenant_upload_dir.mkdir(parents=True, exist_ok=True)
            s_path = resolve_contained_path(settings.upload_dir, tenant_upload_dir / s_filename, tenant_id=tenant_id)
        else:
            s_path = resolve_contained_path(settings.upload_dir, settings.upload_dir / s_filename)

        settings.ensure_directories()
        s_path.write_bytes(raw_bytes)
        try:
            ext_payload = _extraction_agent.run(
                file_path=s_path,
                document_id=doc_id,
                filename=validated.safe_filename,
                file_type=validated.file_type,
                extracted_dir=settings.extracted_dir,
            )
            return validated, doc_id, s_filename, s_path, ext_payload
        except Exception:
            if s_path.exists():
                s_path.unlink(missing_ok=True)
            raise

    try:
        validated, document_id, stored_filename, stored_path, extracted = await run_in_threadpool(
            _validate_write_and_extract
        )
    except DocumentValidationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except DocumentExtractionError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Unexpected error processing upload for user=%s", current_user.email)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to store or extract uploaded document.",
        ) from exc

    ocr_required = bool(extracted.get("ocr_required", False))
    processing_status = "ocr_required" if ocr_required else "uploaded"
    page_count = int(extracted.get("page_count", validated.page_count))

    db_doc = Document(
        tenant_id=tenant_id,
        owner_id=current_user.id,
        document_id=document_id,
        filename=validated.safe_filename,
        stored_filename=stored_filename,
        file_type=validated.file_type,
        file_size=validated.file_size,
        processing_status=processing_status,
        current_stage=processing_status,
        completed_stages_json="[]",
        progress_percent=0,
        page_count=page_count,
        ocr_required=ocr_required,
    )
    db.add(db_doc)
    db.commit()
    db.refresh(db_doc)

    logger.info(
        "Uploaded document_id=%s tenant=%s user=%s file_type=%s pages=%s ocr_required=%s",
        document_id,
        tenant_id,
        current_user.email,
        validated.file_type,
        page_count,
        ocr_required,
    )

    message = (
        extracted["warning"]
        if ocr_required and extracted.get("warning")
        else "Document uploaded and text extracted successfully. Click 'Analyze Contract' to run AI analysis."
    )

    return UploadDocumentResponse(
        document_id=db_doc.document_id,
        filename=db_doc.filename,
        file_type=db_doc.file_type,
        file_size=db_doc.file_size,
        upload_date=db_doc.upload_date,
        processing_status=db_doc.processing_status,
        page_count=db_doc.page_count,
        ocr_required=db_doc.ocr_required,
        warning=extracted.get("warning"),
        message=message,
    )


@router.get("/documents", response_model=list[DocumentSummary])
def list_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List uploaded documents scoped strictly to the authenticated user's tenant."""
    docs = document_scope(db.query(Document), current_user).order_by(Document.upload_date.desc()).all()
    if not docs:
        return []

    doc_ids = [d.document_id for d in docs]
    severity_rows = (
        db.query(RiskAssessment.document_id, RiskAssessment.risk_level, func.count(RiskAssessment.id))
        .filter(
            RiskAssessment.document_id.in_(doc_ids),
            RiskAssessment.risk_score.isnot(None),
            RiskAssessment.risk_level.in_(["critical", "high", "medium", "low"]),
            RiskAssessment.finding_type.notin_(["uncertain_finding", "missing_information", "no_notable_risk"]),
        )
        .group_by(RiskAssessment.document_id, RiskAssessment.risk_level)
        .all()
    )
    counts_by_doc: dict[str, dict[str, int]] = {}
    for d_id, lvl, cnt in severity_rows:
        counts_by_doc.setdefault(d_id, {})[str(lvl).lower()] = int(cnt)

    results: list[DocumentSummary] = []
    for doc in docs:
        summary = DocumentSummary.model_validate(doc)
        c_map = counts_by_doc.get(doc.document_id, {})
        summary.critical_count = c_map.get("critical", 0)
        summary.high_count = c_map.get("high", 0)
        summary.medium_count = c_map.get("medium", 0)
        summary.low_count = c_map.get("low", 0)
        results.append(summary)
    return results


@router.get("/documents/{document_id}", response_model=DocumentDetailResponse)
def get_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Return metadata and extracted page text for a specific document with tenant isolation."""
    doc = get_accessible_document(db, document_id, current_user)

    extracted = load_extracted_document(document_id, settings.extracted_dir)
    return DocumentDetailResponse(
        document=DocumentSummary.model_validate(doc),
        extracted=extracted,
    )


@router.delete("/documents/{document_id}", response_model=DeleteDocumentResponse)
def delete_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Delete a document record along with uploaded, extracted, and report files with role enforcement."""
    doc = db.query(Document).filter(
        Document.document_id == document_id,
        Document.tenant_id == current_user.tenant_id,
    ).first()
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{document_id}' not found.",
        )

    # Role-based deletion authorization:
    # Admin: can delete any document in their tenant.
    # Employee / Legal Reviewer: can only delete documents they personally created.
    if current_user.role != "admin" and doc.owner_id is not None and doc.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete this document. Only the document owner or an organization administrator can delete it.",
        )

    tenant_id = doc.tenant_id or "default_tenant"
    tenant_upload_dir = settings.upload_dir / tenant_id
    if (tenant_upload_dir / doc.stored_filename).exists():
        safe_delete_file(settings.upload_dir, tenant_upload_dir / doc.stored_filename, tenant_id=tenant_id)
    else:
        safe_delete_file(settings.upload_dir, settings.upload_dir / doc.stored_filename)

    safe_delete_file(settings.extracted_dir, settings.extracted_dir / f"{document_id}.json")

    for report in list(doc.reports):
        try:
            safe_delete_file(settings.reports_dir, Path(report.report_path))
        except DocumentValidationError:
            logger.warning("Skipped out-of-bounds report path during delete for %s", document_id)

    db.delete(doc)
    db.commit()

    logger.info("Deleted document_id=%s by user=%s (role=%s)", document_id, current_user.email, current_user.role)
    return DeleteDocumentResponse(
        document_id=document_id,
        deleted=True,
        message=f"Document '{document_id}' and associated artifacts were deleted.",
    )

