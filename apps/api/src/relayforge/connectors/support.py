from __future__ import annotations

from collections.abc import Callable
from typing import Any, TypeVar
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from relayforge.config import get_settings
from relayforge.connectors.errors import ConnectorError
from relayforge.connectors.registry import get_connector
from relayforge.connectors.runtime import build_context
from relayforge.errors import AppError
from relayforge.models import Integration
from relayforge.support_client import NorthstarSupportClient

T = TypeVar("T")


def _northstar_integration(session: Session, organization_id: UUID) -> Integration | None:
    return session.scalar(
        select(Integration).where(
            Integration.organization_id == organization_id,
            Integration.connector_type == "northstar_support",
        )
    )


def _invoke(fn: Callable[[], T]) -> T:
    try:
        return fn()
    except ConnectorError as exc:
        status = 503 if exc.retryable else 400
        if exc.category == "authentication_failure":
            status = 401
        raise AppError(exc.category, exc.message, status) from exc


def get_ticket(session: Session, organization_id: UUID, ticket_id: str) -> dict[str, Any]:
    integration = _northstar_integration(session, organization_id)
    if integration is None:
        return NorthstarSupportClient(get_settings()).get_ticket(ticket_id)
    connector = get_connector("northstar_support")
    context = build_context(session, integration)
    result = _invoke(lambda: connector.read(context, "ticket", query={"ticket_id": ticket_id}))
    return result.records[0]


def get_customer(session: Session, organization_id: UUID, customer_id: str) -> dict[str, Any]:
    integration = _northstar_integration(session, organization_id)
    if integration is None:
        return NorthstarSupportClient(get_settings()).get_customer(customer_id)
    connector = get_connector("northstar_support")
    context = build_context(session, integration)
    result = _invoke(lambda: connector.read(context, "customer", query={"customer_id": customer_id}))
    return result.records[0]


def search_incidents(session: Session, organization_id: UUID, query: str) -> list[dict[str, Any]]:
    integration = _northstar_integration(session, organization_id)
    if integration is None:
        return NorthstarSupportClient(get_settings()).search_incidents(query)
    connector = get_connector("northstar_support")
    context = build_context(session, integration)
    return _invoke(lambda: connector.read(context, "incidents", query={"q": query})).records


def list_tickets(session: Session, organization_id: UUID) -> list[dict[str, Any]]:
    integration = _northstar_integration(session, organization_id)
    if integration is None:
        return NorthstarSupportClient(get_settings()).list_tickets()
    connector = get_connector("northstar_support")
    context = build_context(session, integration)
    return _invoke(lambda: connector.read(context, "tickets")).records


def add_response(
    session: Session, organization_id: UUID, ticket_id: str, body: str, idempotency_key: str
) -> dict[str, Any]:
    integration = _northstar_integration(session, organization_id)
    if integration is None:
        return NorthstarSupportClient(get_settings()).add_response(ticket_id, body, idempotency_key)
    connector = get_connector("northstar_support")
    context = build_context(session, integration)
    result = _invoke(
        lambda: connector.execute_action(
            context,
            "ticket.add_response",
            {"ticket_id": ticket_id, "body": body},
            idempotency_key=idempotency_key,
        )
    )
    if result.uncertain:
        reconciled = connector.reconcile_action(context, idempotency_key)
        if reconciled is None:
            raise AppError("support_timeout", "Simulated support API timed out after accepting the write.", 504)
        return reconciled.response
    return result.response


def get_action(session: Session, organization_id: UUID, idempotency_key: str) -> dict[str, Any] | None:
    integration = _northstar_integration(session, organization_id)
    if integration is None:
        return NorthstarSupportClient(get_settings()).get_action(idempotency_key)
    connector = get_connector("northstar_support")
    context = build_context(session, integration)
    result = connector.reconcile_action(context, idempotency_key)
    return None if result is None else result.response
