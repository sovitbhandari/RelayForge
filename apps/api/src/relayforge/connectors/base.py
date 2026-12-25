from __future__ import annotations

from typing import Any

from relayforge.connectors.errors import UNSUPPORTED, ConnectorError
from relayforge.connectors.types import (
    ActionResult,
    ConnectionTestResult,
    ConnectorContext,
    ConnectorDefinition,
    ReadResult,
)


class BaseConnector:
    definition: ConnectorDefinition

    def validate_config(self, config: dict[str, Any]) -> dict[str, Any]:
        return dict(config)

    def test_connection(self, context: ConnectorContext) -> ConnectionTestResult:
        raise ConnectorError(UNSUPPORTED, f"{self.definition.connector_type} does not support connection testing.")

    def health(self, context: ConnectorContext) -> dict[str, Any]:
        result = self.test_connection(context)
        return {"ok": result.ok, "status": result.status, "detail": result.detail}

    def discover_resources(self, context: ConnectorContext) -> list[dict[str, Any]]:
        raise ConnectorError(UNSUPPORTED, f"{self.definition.connector_type} does not support resource discovery.")

    def read(
        self,
        context: ConnectorContext,
        resource: str,
        *,
        cursor: str | None = None,
        query: dict[str, Any] | None = None,
    ) -> ReadResult:
        raise ConnectorError(UNSUPPORTED, f"{self.definition.connector_type} does not support reads.")

    def execute_action(
        self,
        context: ConnectorContext,
        action: str,
        params: dict[str, Any],
        *,
        idempotency_key: str,
    ) -> ActionResult:
        raise ConnectorError(UNSUPPORTED, f"{self.definition.connector_type} does not support external actions.")

    def reconcile_action(self, context: ConnectorContext, idempotency_key: str) -> ActionResult | None:
        return None

    def process_webhook(
        self, context: ConnectorContext, payload: dict[str, Any], headers: dict[str, str]
    ) -> dict[str, Any]:
        raise ConnectorError(UNSUPPORTED, f"{self.definition.connector_type} does not support webhook processing.")

    def refresh_credentials(self, context: ConnectorContext) -> dict[str, str]:
        raise ConnectorError(UNSUPPORTED, f"{self.definition.connector_type} does not support credential refresh.")

    def require_capability(self, capability: str) -> None:
        if capability not in self.definition.capabilities:
            raise ConnectorError(UNSUPPORTED, f"{self.definition.connector_type} does not advertise {capability}.")
