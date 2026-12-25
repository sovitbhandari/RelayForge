from __future__ import annotations

from typing import Any

from relayforge.config import get_settings
from relayforge.connectors.base import BaseConnector
from relayforge.connectors.errors import VALIDATION, ConnectorError
from relayforge.connectors.ssrf import resolve_and_validate
from relayforge.connectors.types import (
    ActionResult,
    ConnectionTestResult,
    ConnectorContext,
    ConnectorDefinition,
    ReadResult,
)
from relayforge.errors import AppError
from relayforge.support_client import NorthstarSupportClient

NORTHSTAR_DEFINITION = ConnectorDefinition(
    connector_type="northstar_support",
    display_name="Northstar simulated support",
    description="Labeled simulated support API used by the Northstar vertical slice. Not a live Zendesk connection.",
    version="1.0.0",
    capabilities=(
        "test_connection",
        "discover_resources",
        "read",
        "execute_action",
        "health_check",
    ),
    config_schema={
        "type": "object",
        "properties": {"base_url": {"type": "string"}},
    },
    auth_requirements={"types": ["none"]},
    operations=("test_connection", "read", "execute_action", "health_check"),
    action_risk={"ticket.add_response": "sensitive"},
    simulated=True,
)


class NorthstarSupportConnector(BaseConnector):
    definition = NORTHSTAR_DEFINITION

    def validate_config(self, config: dict[str, Any]) -> dict[str, Any]:
        base_url = str(config.get("base_url") or get_settings().northstar_sim_url).rstrip("/")
        resolve_and_validate(base_url)
        return {**config, "base_url": base_url}

    def _client(self, context: ConnectorContext) -> NorthstarSupportClient:
        settings = get_settings()
        client = NorthstarSupportClient(settings)
        client.base_url = context.config.get("base_url") or settings.northstar_sim_url
        return client

    def test_connection(self, context: ConnectorContext) -> ConnectionTestResult:
        health = self._client(context).health()
        return ConnectionTestResult(
            ok=True,
            status="simulated",
            detail=health,
            verified_live=False,
        )

    def discover_resources(self, context: ConnectorContext) -> list[dict[str, Any]]:
        return [
            {"name": "tickets", "kind": "collection"},
            {"name": "customers", "kind": "collection"},
            {"name": "incidents", "kind": "collection"},
        ]

    def read(
        self,
        context: ConnectorContext,
        resource: str,
        *,
        cursor: str | None = None,
        query: dict[str, Any] | None = None,
    ) -> ReadResult:
        client = self._client(context)
        query = query or {}
        try:
            if resource == "tickets":
                records = client.list_tickets()
            elif resource == "ticket":
                records = [client.get_ticket(str(query.get("ticket_id")))]
            elif resource == "customer":
                records = [client.get_customer(str(query.get("customer_id")))]
            elif resource == "incidents":
                records = client.search_incidents(str(query.get("q") or ""))
            else:
                raise ConnectorError(VALIDATION, "Unknown Northstar resource.")
        except AppError as exc:
            raise ConnectorError(VALIDATION, exc.message, status_code=exc.status_code) from exc
        return ReadResult(records=records, next_cursor=None, raw_count=len(records))

    def execute_action(
        self,
        context: ConnectorContext,
        action: str,
        params: dict[str, Any],
        *,
        idempotency_key: str,
    ) -> ActionResult:
        if action != "ticket.add_response":
            raise ConnectorError(VALIDATION, "Unsupported Northstar action.")
        client = self._client(context)
        try:
            response = client.add_response(str(params["ticket_id"]), str(params["body"]), idempotency_key)
        except AppError as exc:
            if exc.status_code in {503, 504}:
                reconciled = client.get_action(idempotency_key)
                if reconciled is None:
                    return ActionResult(status="uncertain", external_id=None, response={}, uncertain=True)
                response = reconciled
            else:
                raise ConnectorError(VALIDATION, exc.message, status_code=exc.status_code) from exc
        return ActionResult(
            status="succeeded",
            external_id=str(response.get("id") or ""),
            response=response,
        )

    def reconcile_action(self, context: ConnectorContext, idempotency_key: str) -> ActionResult | None:
        record = self._client(context).get_action(idempotency_key)
        if record is None:
            return None
        return ActionResult(status="succeeded", external_id=str(record.get("id") or ""), response=record)
