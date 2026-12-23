import asyncio
from typing import Any

from temporalio.client import Client

from relayforge.config import get_settings
from relayforge.errors import AppError


async def signal_approval(temporal_workflow_id: str, payload: dict[str, Any]) -> None:
    settings = get_settings()
    try:
        client = await Client.connect(settings.temporal_address, namespace=settings.temporal_namespace)
        handle = client.get_workflow_handle(temporal_workflow_id)
        await handle.signal("submit_decision", payload)
    except Exception as exc:
        raise AppError("workflow_unavailable", "Unable to signal the workflow execution.", 503) from exc


def signal_approval_sync(temporal_workflow_id: str, payload: dict[str, Any]) -> None:
    asyncio.run(signal_approval(temporal_workflow_id, payload))
