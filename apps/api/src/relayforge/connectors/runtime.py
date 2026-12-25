from __future__ import annotations

import time
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from relayforge.config import get_settings
from relayforge.connectors.credentials import redact_secrets, resolve_credentials
from relayforge.connectors.errors import ConnectorError
from relayforge.connectors.registry import get_connector
from relayforge.connectors.types import ConnectorContext
from relayforge.errors import AppError
from relayforge.models import ConnectorMetric, Integration
from relayforge.rate_limit import enforce_connector_rate_limit
from relayforge.security import utcnow


def load_integration(session: Session, organization_id: UUID, integration_id: UUID) -> Integration:
    integration = session.get(Integration, integration_id)
    if integration is None or integration.organization_id != organization_id:
        raise AppError("not_found", "Integration not found.", 404)
    return integration


def build_context(session: Session, integration: Integration, correlation_id: str | None = None) -> ConnectorContext:
    connector = get_connector(integration.connector_type)
    config = connector.validate_config(dict(integration.config or {}))
    credentials = resolve_credentials(session, integration.credential_id)
    return ConnectorContext(
        organization_id=str(integration.organization_id),
        integration_id=str(integration.id),
        config=config,
        credentials=credentials,
        correlation_id=correlation_id,
    )


def record_metric(
    session: Session,
    *,
    organization_id: UUID,
    integration_id: UUID | None,
    operation: str,
    outcome: str,
    latency_ms: int,
    record_count: int = 0,
    error_category: str | None = None,
) -> None:
    session.add(
        ConnectorMetric(
            organization_id=organization_id,
            integration_id=integration_id,
            operation=operation,
            outcome=outcome,
            latency_ms=latency_ms,
            record_count=record_count,
            error_category=error_category,
        )
    )


def invoke(session: Session, integration: Integration, operation: str, fn):  # type: ignore[no-untyped-def]
    started = time.perf_counter()
    enforce_connector_rate_limit(get_settings(), str(integration.organization_id))
    try:
        result = fn()
        record_metric(
            session,
            organization_id=integration.organization_id,
            integration_id=integration.id,
            operation=operation,
            outcome="succeeded",
            latency_ms=int((time.perf_counter() - started) * 1000),
            record_count=_record_count(result),
        )
        return result
    except ConnectorError as exc:
        record_metric(
            session,
            organization_id=integration.organization_id,
            integration_id=integration.id,
            operation=operation,
            outcome="failed",
            latency_ms=int((time.perf_counter() - started) * 1000),
            error_category=exc.category,
        )
        integration.last_error = exc.message
        integration.updated_at = utcnow()
        if exc.category == "authentication_failure":
            integration.status = "auth_failed"
        elif exc.category == "rate_limit":
            integration.status = "rate_limited"
        elif exc.category == "temporary_network_failure":
            integration.status = "degraded"
        raise AppError(exc.category, exc.message, _status_for(exc), redact_secrets(exc.details)) from exc


def _record_count(result: Any) -> int:
    raw_count = getattr(result, "raw_count", None)
    if isinstance(raw_count, int):
        return raw_count
    if isinstance(result, list):
        return len(result)
    return 0


def _status_for(exc: ConnectorError) -> int:
    if exc.category == "authentication_failure":
        return 401
    if exc.category in {"authorization_failure", "ssrf_blocked"}:
        return 403
    if exc.category == "rate_limit":
        return 429
    if exc.category == "temporary_network_failure":
        return 503
    if exc.category == "unsupported_operation":
        return 400
    return 400


def public_integration(integration: Integration) -> dict[str, Any]:
    connector = get_connector(integration.connector_type)
    display_status = integration.status
    if integration.simulated and integration.status in {"connected", "simulated"}:
        display_status = "simulated"
    if not integration.enabled and integration.status != "disabled":
        display_status = integration.status if integration.last_test_at else "configured"
    return {
        "id": str(integration.id),
        "name": integration.name,
        "connector_type": integration.connector_type,
        "status": display_status,
        "enabled": integration.enabled,
        "simulated": integration.simulated,
        "verified_live": integration.verified_live,
        "config": redact_secrets(dict(integration.config or {})),
        "credential_id": str(integration.credential_id) if integration.credential_id else None,
        "capabilities": list(connector.definition.capabilities),
        "last_test_at": integration.last_test_at.isoformat() if integration.last_test_at else None,
        "last_test_status": integration.last_test_status,
        "last_sync_at": integration.last_sync_at.isoformat() if integration.last_sync_at else None,
        "last_error": integration.last_error,
        "created_at": integration.created_at.isoformat() if integration.created_at else None,
    }
