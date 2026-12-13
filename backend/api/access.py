"""Shared document access control: tenant isolation plus per-owner scoping for employees."""

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.database import Document, User


def document_scope(query, user: User):
    """Restrict a Document query to what `user` may see.

    - Always limited to the user's tenant.
    - Employees only see documents they own (or legacy unassigned ones).
    - Admins and legal reviewers see every document in their tenant.
    """
    query = query.filter(Document.tenant_id == user.tenant_id)
    if user.role == "employee":
        query = query.filter((Document.owner_id == user.id) | (Document.owner_id.is_(None)))
    return query


def get_accessible_document(db: Session, document_id: str, user: User) -> Document:
    """Return the document or raise 404.

    404 (not 403) is used for both "missing" and "not yours" so document IDs cannot be enumerated.
    """
    doc = document_scope(db.query(Document), user).filter(Document.document_id == document_id).first()
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{document_id}' not found.",
        )
    return doc
