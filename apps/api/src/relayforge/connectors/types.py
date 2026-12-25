from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

CAPABILITIES = (
    "authenticate",
    "test_connection",
    "discover_resources",
    "read",
    "incremental_sync",
    "execute_action",
    "process_webhook",
    "health_check",
    "refresh_credentials",
)


@dataclass(frozen=True)
class ConnectorDefinition:
    connector_type: str
    display_name: str
    description: str
    version: str
    capabilities: tuple[str, ...]
    config_schema: dict[str, Any]
    auth_requirements: dict[str, Any]
    operations: tuple[str, ...]
    action_risk: dict[str, str]
    simulated: bool = False


@dataclass
class ConnectorContext:
    organization_id: str
    integration_id: str
    config: dict[str, Any]
    credentials: dict[str, str] = field(default_factory=dict)
    correlation_id: str | None = None


@dataclass
class ConnectionTestResult:
    ok: bool
    status: str
    detail: dict[str, Any]
    verified_live: bool = False


@dataclass
class ReadResult:
    records: list[dict[str, Any]]
    next_cursor: str | None = None
    raw_count: int = 0


@dataclass
class ActionResult:
    status: str
    external_id: str | None
    response: dict[str, Any]
    uncertain: bool = False


class Connector(Protocol):
    definition: ConnectorDefinition

    def validate_config(self, config: dict[str, Any]) -> dict[str, Any]: ...

    def test_connection(self, context: ConnectorContext) -> ConnectionTestResult: ...

    def health(self, context: ConnectorContext) -> dict[str, Any]: ...

    def discover_resources(self, context: ConnectorContext) -> list[dict[str, Any]]: ...

    def read(
        self,
        context: ConnectorContext,
        resource: str,
        *,
        cursor: str | None = None,
        query: dict[str, Any] | None = None,
    ) -> ReadResult: ...

    def execute_action(
        self,
        context: ConnectorContext,
        action: str,
        params: dict[str, Any],
        *,
        idempotency_key: str,
    ) -> ActionResult: ...

    def reconcile_action(self, context: ConnectorContext, idempotency_key: str) -> ActionResult | None: ...
