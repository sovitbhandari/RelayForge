from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from relayforge.config import get_settings
from relayforge.db import get_db
from relayforge.deps import AuthContext, require_org_permission
from relayforge.models import Organization
from relayforge.schemas import SupportTicketEventRequest
from relayforge.services import events as event_service
from relayforge.support_client import NorthstarSupportClient

router = APIRouter(tags=["events"])


@router.post("/api/v1/events", status_code=202)
def ingest_event(
    payload: SupportTicketEventRequest,
    request: Request,
    context: AuthContext = Depends(require_org_permission("workflows.execute")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    assert context.organization_id is not None
    return event_service.ingest_support_event(
        db,
        context.organization_id,
        payload,
        actor_user_id=context.actor_user_id,
        actor_type=context.actor_type,
        correlation_id=getattr(request.state, "request_id", None),
    )


@router.get("/api/v1/events")
def list_events(
    context: AuthContext = Depends(require_org_permission("executions.read")),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    assert context.organization_id is not None
    return event_service.list_events(db, context.organization_id)


@router.get("/api/v1/support/tickets")
def list_tickets(
    context: AuthContext = Depends(require_org_permission("integrations.read")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    assert context.organization_id is not None
    organization = db.get(Organization, context.organization_id)
    items = []
    if organization is not None and organization.slug == "northstar-software":
        items = [
            ticket
            for ticket in NorthstarSupportClient(get_settings()).list_tickets()
            if ticket.get("id") != "NS-INVALID-AI"
        ]
    return {
        "simulated": True,
        "label": "Simulated Northstar support API. Not a live Zendesk integration.",
        "items": items,
    }


@router.get("/api/v1/support/tickets/{ticket_id}")
def get_ticket(
    ticket_id: str,
    context: AuthContext = Depends(require_org_permission("integrations.read")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    assert context.organization_id is not None
    organization = db.get(Organization, context.organization_id)
    if organization is None or organization.slug != "northstar-software":
        from relayforge.errors import AppError

        raise AppError("not_found", "Simulated ticket not found.", 404)
    ticket = NorthstarSupportClient(get_settings()).get_ticket(ticket_id)
    return {"simulated": True, "ticket": ticket}
