from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from relayforge.audit import write_audit
from relayforge.errors import AppError
from relayforge.knowledge import get_knowledge_retriever
from relayforge.models import Document
from relayforge.schemas import DocumentCreateRequest


def to_document_response(document: Document) -> dict[str, object]:
    return {
        "id": str(document.id),
        "organization_id": str(document.organization_id),
        "title": document.title,
        "source": document.source,
        "source_uri": document.source_uri,
        "content": document.content,
        "metadata": document.metadata_json,
        "created_at": document.created_at.isoformat() if document.created_at else None,
    }


def list_documents(session: Session, organization_id: UUID) -> list[dict[str, object]]:
    documents = session.scalars(
        select(Document).where(Document.organization_id == organization_id).order_by(Document.created_at.desc())
    ).all()
    return [to_document_response(document) for document in documents]


def create_document(
    session: Session,
    organization_id: UUID,
    actor_user_id: UUID | None,
    payload: DocumentCreateRequest,
    correlation_id: str | None,
) -> dict[str, object]:
    document = Document(
        organization_id=organization_id,
        title=payload.title.strip(),
        source=payload.source,
        source_uri=payload.source_uri,
        content=payload.content,
        metadata_json=payload.metadata,
    )
    session.add(document)
    session.flush()
    write_audit(
        session,
        action="document.ingest",
        resource_type="document",
        resource_id=str(document.id),
        outcome="success",
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        correlation_id=correlation_id,
        metadata={"title": document.title, "source": document.source},
    )
    return to_document_response(document)


def search_documents(session: Session, organization_id: UUID, query: str) -> list[dict[str, object]]:
    if not query.strip():
        raise AppError("invalid_query", "Search query is required.", 400)
    return get_knowledge_retriever().search(session, organization_id, query)
