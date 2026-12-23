from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from relayforge.audit import write_audit
from relayforge.errors import AppError
from relayforge.models import Event, OutboxMessage, WorkflowDefinition, WorkflowVersion
from relayforge.schemas import SupportTicketEventRequest
from relayforge.security import utcnow


def to_event_response(event: Event, duplicate: bool = False) -> dict[str, object]:
    return {
        "id": str(event.id),
        "organization_id": str(event.organization_id),
        "source": event.source,
        "event_type": event.event_type,
        "schema_version": event.schema_version,
        "source_event_id": event.source_event_id,
        "correlation_id": event.correlation_id,
        "causation_id": event.causation_id,
        "payload": event.payload,
        "processing_status": event.processing_status,
        "error_detail": event.error_detail,
        "duplicate": duplicate,
        "received_at": event.received_at.isoformat() if event.received_at else None,
    }


def list_events(session: Session, organization_id: UUID) -> list[dict[str, object]]:
    events = session.scalars(
        select(Event).where(Event.organization_id == organization_id).order_by(Event.received_at.desc())
    ).all()
    return [to_event_response(event) for event in events]


def ingest_support_event(
    session: Session,
    organization_id: UUID,
    payload: SupportTicketEventRequest,
    *,
    actor_user_id: UUID | None,
    actor_type: str,
    correlation_id: str | None,
) -> dict[str, object]:
    existing = session.scalar(
        select(Event).where(
            Event.organization_id == organization_id,
            Event.source == payload.source,
            Event.source_event_id == payload.source_event_id,
        )
    )
    if existing is not None:
        return to_event_response(existing, duplicate=True)

    published = session.scalar(
        select(WorkflowVersion)
        .join(WorkflowDefinition, WorkflowDefinition.id == WorkflowVersion.definition_id)
        .where(
            WorkflowDefinition.organization_id == organization_id,
            WorkflowDefinition.workflow_key == "support-investigation",
            WorkflowVersion.status == "published",
        )
        .order_by(WorkflowVersion.version.desc())
    )
    if published is None:
        raise AppError(
            "workflow_unavailable",
            "No published support investigation workflow exists for this organization.",
            409,
        )

    event = Event(
        id=uuid4(),
        organization_id=organization_id,
        source=payload.source,
        event_type=payload.event_type,
        schema_version=payload.schema_version,
        source_event_id=payload.source_event_id,
        correlation_id=correlation_id or str(uuid4()),
        causation_id=payload.causation_id,
        payload=payload.model_dump(mode="json"),
        processing_status="accepted",
        received_at=utcnow(),
    )
    session.add(event)
    try:
        with session.begin_nested():
            session.flush()
    except IntegrityError:
        duplicate = session.scalar(
            select(Event).where(
                Event.organization_id == organization_id,
                Event.source == payload.source,
                Event.source_event_id == payload.source_event_id,
            )
        )
        if duplicate is None:
            raise
        return to_event_response(duplicate, duplicate=True)

    session.add(
        OutboxMessage(
            organization_id=organization_id,
            event_id=event.id,
            topic="workflow.start.support-investigation",
            payload={
                "event_id": str(event.id),
                "organization_id": str(organization_id),
                "ticket_id": payload.ticket_id,
                "correlation_id": event.correlation_id,
                "version_id": str(published.id),
                "definition_id": str(published.definition_id),
            },
            status="pending",
            attempts=0,
        )
    )
    event.processing_status = "queued"
    write_audit(
        session,
        action="event.ingest",
        resource_type="event",
        resource_id=str(event.id),
        outcome="success",
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        actor_type=actor_type,
        correlation_id=event.correlation_id,
        metadata={"source_event_id": payload.source_event_id, "ticket_id": payload.ticket_id},
    )
    session.flush()
    return to_event_response(event, duplicate=False)
