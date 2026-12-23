from typing import Any, Protocol
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from relayforge.models import Document


class KnowledgeRetriever(Protocol):
    def search(self, session: Session, organization_id: UUID, query: str, limit: int = 5) -> list[dict[str, Any]]:
        """Return tenant-scoped evidence documents. Later implementations may add vector search."""


class KeywordKnowledgeRetriever:
    def search(self, session: Session, organization_id: UUID, query: str, limit: int = 5) -> list[dict[str, Any]]:
        terms = [term for term in query.lower().replace("/", " ").split() if len(term) > 2][:8]
        statement = select(Document).where(Document.organization_id == organization_id)
        if terms:
            filters = []
            for term in terms:
                pattern = f"%{term}%"
                filters.append(Document.title.ilike(pattern))
                filters.append(Document.content.ilike(pattern))
            statement = statement.where(or_(*filters))
        documents = session.scalars(statement.order_by(Document.created_at.desc()).limit(limit)).all()
        if not documents:
            documents = session.scalars(
                select(Document)
                .where(Document.organization_id == organization_id)
                .order_by(Document.created_at.desc())
                .limit(limit)
            ).all()
        return [
            {
                "id": str(document.id),
                "title": document.title,
                "source": document.source,
                "source_uri": document.source_uri,
                "excerpt": document.content[:280],
                "content": document.content,
                "metadata": document.metadata_json,
            }
            for document in documents
        ]


def get_knowledge_retriever() -> KeywordKnowledgeRetriever:
    return KeywordKnowledgeRetriever()
