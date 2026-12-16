"""FastAPI application entrypoint for LegalEase."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api import (
    analysis_router,
    auth_router,
    comparison_router,
    reports_router,
    upload_router,
)
from backend.api.auth import get_active_rate_limiter_backend
from backend.config import LEGAL_DISCLAIMER, get_settings
from backend.database import Document, init_db
from backend.database import db as db_module
from backend.schemas.report import HealthResponse


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    settings.validate_production_security()
    settings.ensure_directories()
    init_db()

    # Stale background job recovery on server startup
    try:
        with db_module.SessionLocal() as db:
            stale_jobs = db.query(Document).filter(
                Document.processing_status.in_(["queued", "processing"])
            ).all()
            if stale_jobs:
                logger.warning(
                    "Detected %d uncompleted contract analysis jobs from prior server session. Resetting to failed.",
                    len(stale_jobs),
                )
                for doc in stale_jobs:
                    doc.processing_status = "failed"
                    doc.current_stage = "interrupted"
                    doc.last_error = "Analysis was interrupted by server restart. Ready to retry."
                db.commit()
    except Exception as exc:
        logger.error("Failed to recover stale background analysis jobs on startup: %s", exc)

    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="AI-Powered Legal Document Intelligence & Risk Assessment Platform",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.get_allowed_origins(),
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Accept", "X-CSRF-Token", "X-Requested-With"],
    )

    @app.get("/health", response_model=HealthResponse, tags=["System"])
    def health_check(verify_llm: bool = False) -> HealthResponse:
        from backend.services.llm_service import LLMService, get_provider_connectivity

        current = get_settings()
        active_provider = current.active_llm_provider
        if active_provider == "ollama":
            active_model = f"Ollama ({current.ollama_model}, local)"
        elif active_provider == "groq":
            active_model = f"Groq ({current.groq_model})"
        elif active_provider == "gemini":
            active_model = current.gemini_model
        else:
            active_model = "Deterministic Fallback"

        if active_provider is None:
            llm_status = "not_configured"
            llm_status_detail = "No LLM provider is configured (set LLM_PROVIDER or an API key)."
        elif verify_llm:
            llm_status, llm_status_detail = LLMService().verify_connectivity()
        else:
            cached = get_provider_connectivity(active_provider)
            if cached is not None:
                llm_status, llm_status_detail = cached
            else:
                llm_status = "configured"
                llm_status_detail = ("Local Ollama model configured; live connectivity not yet verified." if active_provider == "ollama" else "Credentials configured; live connectivity not yet verified.")

        return HealthResponse(
            status="ok",
            app=current.app_name,
            version=current.app_version,
            gemini_configured=current.has_gemini_key,
            groq_configured=current.has_groq_key,
            llm_model=active_model,
            llm_status=llm_status,
            llm_status_detail=llm_status_detail,
            max_upload_size_mb=current.max_upload_size_mb,
            rate_limiter_backend=get_active_rate_limiter_backend(),
            disclaimer=LEGAL_DISCLAIMER,
        )

    app.include_router(auth_router)
    app.include_router(upload_router)
    app.include_router(analysis_router)
    app.include_router(comparison_router)
    app.include_router(reports_router)
    return app


app = create_app()
