from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from relayforge.db import get_db
from relayforge.deps import AuthContext, require_org_permission
from relayforge.errors import AppError
from relayforge.schemas import DocumentCreateRequest
from relayforge.services import documents as document_service

router = APIRouter(prefix="/api/v1/documents", tags=["documents"])


@router.get("")
def list_documents(
    context: AuthContext = Depends(require_org_permission("documents.read")),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    assert context.organization_id is not None
    return document_service.list_documents(db, context.organization_id)


@router.post("", status_code=201)
def create_document(
    payload: DocumentCreateRequest,
    request: Request,
    context: AuthContext = Depends(require_org_permission("documents.manage")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    if context.organization_id is None:
        raise AppError("forbidden", "You do not have permission to perform this action.", 403)
    return document_service.create_document(
        db,
        context.organization_id,
        context.actor_user_id,
        payload,
        getattr(request.state, "request_id", None),
    )


@router.get("/search")
def search_documents(
    context: AuthContext = Depends(require_org_permission("documents.read")),
    db: Session = Depends(get_db),
    q: str = Query(min_length=1),
) -> dict[str, object]:
    assert context.organization_id is not None
    return {
        "query": q,
        "retriever": "keyword",
        "items": document_service.search_documents(db, context.organization_id, q),
    }
