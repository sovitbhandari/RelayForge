from fastapi import APIRouter, Depends

from relayforge.config import get_settings
from relayforge.deps import AuthContext, require_org_permission
from relayforge.support_client import NorthstarSupportClient

router = APIRouter(prefix="/api/v1/integrations", tags=["integrations"])


@router.get("")
def list_integrations(
    _: AuthContext = Depends(require_org_permission("integrations.read")),
) -> dict[str, object]:
    settings = get_settings()
    client = NorthstarSupportClient(settings)
    try:
        health = client.health()
        status = "healthy"
        detail = health
    except Exception as exc:
        status = "unavailable"
        detail = {"error": str(exc)}
    return {
        "items": [
            {
                "id": "northstar-support-simulated",
                "name": "Northstar simulated support API",
                "kind": "simulated",
                "status": status,
                "base_url": settings.northstar_sim_url,
                "capabilities": ["read_tickets", "read_customers", "search_incidents", "write_responses"],
                "detail": detail,
                "label": "Simulated integration for local development. Not a live customer system.",
            }
        ]
    }
