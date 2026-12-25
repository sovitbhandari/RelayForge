from collections.abc import Callable
from typing import Any, TypeVar
from uuid import UUID

from sqlalchemy.orm import Session
from temporalio import activity

from relayforge.ai import get_ai_provider
from relayforge.connectors import support as support_connector
from relayforge.db import SessionLocal, apply_rls_context
from relayforge.errors import AppError
from relayforge.execution.store import (
    complete_execution,
    create_approval,
    get_or_create_action,
    record_step,
    upsert_execution,
)
from relayforge.hashing import canonical_hash
from relayforge.knowledge import get_knowledge_retriever
from relayforge.models import ApprovalRequest, WorkflowExecution
from relayforge.security import utcnow

T = TypeVar("T")


def _session() -> Session:
    session = SessionLocal()
    session.begin()
    apply_rls_context(session)
    return session


def _run(organization_id: str, fn: Callable[[Session], T]) -> T:
    session = _session()
    try:
        apply_rls_context(session, organization_id=UUID(organization_id))
        result = fn(session)
        session.commit()
        return result
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@activity.defn
def start_execution_activity(payload: dict[str, Any]) -> dict[str, Any]:
    def inner(session: Session) -> dict[str, Any]:
        execution = upsert_execution(
            session,
            organization_id=UUID(payload["organization_id"]),
            definition_id=UUID(payload["definition_id"]),
            version_id=UUID(payload["version_id"]),
            event_id=UUID(payload["event_id"]),
            temporal_workflow_id=payload["temporal_workflow_id"],
            correlation_id=payload["correlation_id"],
            input_json=payload,
        )
        return {"execution_id": str(execution.id)}

    return _run(payload["organization_id"], inner)


@activity.defn
def retrieve_ticket_activity(payload: dict[str, Any]) -> dict[str, Any]:
    def inner(session: Session) -> dict[str, Any]:
        ticket = support_connector.get_ticket(session, UUID(payload["organization_id"]), payload["ticket_id"])
        record_step(
            session,
            organization_id=UUID(payload["organization_id"]),
            execution_id=UUID(payload["execution_id"]),
            step_key="retrieve_ticket",
            step_type="connector.read",
            status="succeeded",
            input_json={"ticket_id": payload["ticket_id"]},
            output_json=ticket,
            attempt=activity.info().attempt,
        )
        return ticket

    return _run(payload["organization_id"], inner)


@activity.defn
def retrieve_customer_activity(payload: dict[str, Any]) -> dict[str, Any]:
    def inner(session: Session) -> dict[str, Any]:
        customer = support_connector.get_customer(session, UUID(payload["organization_id"]), payload["customer_id"])
        record_step(
            session,
            organization_id=UUID(payload["organization_id"]),
            execution_id=UUID(payload["execution_id"]),
            step_key="retrieve_customer",
            step_type="connector.read",
            status="succeeded",
            input_json={"customer_id": payload["customer_id"]},
            output_json=customer,
            attempt=activity.info().attempt,
        )
        return customer

    return _run(payload["organization_id"], inner)


@activity.defn
def search_knowledge_activity(payload: dict[str, Any]) -> list[dict[str, Any]]:
    def inner(session: Session) -> list[dict[str, Any]]:
        documents = get_knowledge_retriever().search(
            session, UUID(payload["organization_id"]), payload["query"], limit=5
        )
        record_step(
            session,
            organization_id=UUID(payload["organization_id"]),
            execution_id=UUID(payload["execution_id"]),
            step_key="retrieve_evidence",
            step_type="knowledge.search",
            status="succeeded",
            input_json={"query": payload["query"]},
            output_json={"documents": documents},
            attempt=activity.info().attempt,
        )
        return documents

    return _run(payload["organization_id"], inner)


@activity.defn
def search_incidents_activity(payload: dict[str, Any]) -> list[dict[str, Any]]:
    def inner(session: Session) -> list[dict[str, Any]]:
        incidents = support_connector.search_incidents(session, UUID(payload["organization_id"]), payload["query"])
        record_step(
            session,
            organization_id=UUID(payload["organization_id"]),
            execution_id=UUID(payload["execution_id"]),
            step_key="search_incidents",
            step_type="incident.search",
            status="succeeded",
            input_json={"query": payload["query"]},
            output_json={"incidents": incidents},
            attempt=activity.info().attempt,
        )
        return incidents

    return _run(payload["organization_id"], inner)


@activity.defn
def investigate_activity(payload: dict[str, Any]) -> dict[str, Any]:
    result = get_ai_provider().investigate(payload["context"]).model_dump()

    def inner(session: Session) -> dict[str, Any]:
        record_step(
            session,
            organization_id=UUID(payload["organization_id"]),
            execution_id=UUID(payload["execution_id"]),
            step_key="investigate",
            step_type="ai.investigate",
            status="succeeded",
            input_json={"provider": "mock"},
            output_json=result,
            attempt=activity.info().attempt,
        )
        execution = session.get(WorkflowExecution, UUID(payload["execution_id"]))
        if execution is not None:
            execution.output_json = result
        return result

    return _run(payload["organization_id"], inner)


@activity.defn
def create_approval_activity(payload: dict[str, Any]) -> dict[str, Any]:
    def inner(session: Session) -> dict[str, Any]:
        approval = create_approval(
            session,
            organization_id=UUID(payload["organization_id"]),
            execution_id=UUID(payload["execution_id"]),
            investigation=payload["investigation"],
            correlation_id=payload["correlation_id"],
        )
        record_step(
            session,
            organization_id=UUID(payload["organization_id"]),
            execution_id=UUID(payload["execution_id"]),
            step_key="approve_response",
            step_type="human.approval",
            status="waiting",
            input_json={"approval_id": str(approval.id)},
            output_json={"status": approval.status, "expires_at": approval.expires_at.isoformat()},
        )
        return {
            "approval_id": str(approval.id),
            "expires_at": approval.expires_at.isoformat(),
            "action_params_hash": approval.action_params_hash,
        }

    return _run(payload["organization_id"], inner)


@activity.defn
def execute_approved_action_activity(payload: dict[str, Any]) -> dict[str, Any]:
    def inner(session: Session) -> dict[str, Any]:
        approval = session.get(ApprovalRequest, UUID(payload["approval_id"]))
        if approval is None or approval.organization_id != UUID(payload["organization_id"]):
            raise AppError("not_found", "Approval request not found.", 404)
        if approval.status != "approved":
            raise AppError("approval_required", "The action is not approved.", 409)
        if approval.expires_at <= utcnow():
            approval.status = "expired"
            raise AppError("approval_expired", "This approval request has expired.", 409)
        if canonical_hash(approval.action_params) != approval.action_params_hash:
            approval.status = "invalidated"
            raise AppError("approval_invalidated", "Approved parameters no longer match the stored hash.", 409)
        if payload.get("expected_params_hash") and payload["expected_params_hash"] != approval.action_params_hash:
            raise AppError("approval_invalidated", "Approved parameters no longer match the workflow snapshot.", 409)

        action = get_or_create_action(
            session,
            organization_id=UUID(payload["organization_id"]),
            execution_id=UUID(payload["execution_id"]),
            approval=approval,
        )
        if action.status == "succeeded" and action.response_json is not None:
            return {"action_id": action.action_id, "response": action.response_json, "duplicate": True}

        action.attempts += 1
        action.status = "in_progress"
        session.flush()
        ticket_id = str(approval.action_params["ticket_id"])
        body = str(approval.action_params["body"])
        try:
            response = support_connector.add_response(
                session, UUID(payload["organization_id"]), ticket_id, body, action.idempotency_key
            )
        except AppError as exc:
            if exc.status_code in {503, 504}:
                reconciled = support_connector.get_action(
                    session, UUID(payload["organization_id"]), action.idempotency_key
                )
                if reconciled is None:
                    action.status = "uncertain"
                    action.error_detail = exc.message
                    raise
                response = reconciled
            else:
                action.status = "failed"
                action.error_detail = exc.message
                raise
        action.status = "succeeded"
        action.response_json = response
        action.external_id = str(response.get("id") or response.get("response_id") or "")
        action.completed_at = utcnow()
        record_step(
            session,
            organization_id=UUID(payload["organization_id"]),
            execution_id=UUID(payload["execution_id"]),
            step_key="update_ticket",
            step_type="connector.action",
            status="succeeded",
            input_json={"approval_id": str(approval.id), "action_id": action.action_id},
            output_json=response,
            attempt=activity.info().attempt,
        )
        return {"action_id": action.action_id, "response": response, "duplicate": False}

    return _run(payload["organization_id"], inner)


@activity.defn
def finalize_execution_activity(payload: dict[str, Any]) -> None:
    def inner(session: Session) -> None:
        if payload.get("approval_id") and payload.get("decision") in {"rejected", "expired", "changes_requested"}:
            record_step(
                session,
                organization_id=UUID(payload["organization_id"]),
                execution_id=UUID(payload["execution_id"]),
                step_key="approve_response",
                step_type="human.approval",
                status=payload["decision"],
                output_json={"decision": payload["decision"]},
            )
        elif payload.get("approval_id") and payload.get("decision") == "approved":
            record_step(
                session,
                organization_id=UUID(payload["organization_id"]),
                execution_id=UUID(payload["execution_id"]),
                step_key="approve_response",
                step_type="human.approval",
                status="succeeded",
                output_json={"decision": "approved"},
            )
        complete_execution(
            session,
            organization_id=UUID(payload["organization_id"]),
            execution_id=UUID(payload["execution_id"]),
            status=payload["status"],
            output=payload.get("output"),
            error_detail=payload.get("error_detail"),
            correlation_id=payload.get("correlation_id"),
        )

    _run(payload["organization_id"], inner)


@activity.defn
def fail_step_activity(payload: dict[str, Any]) -> None:
    def inner(session: Session) -> None:
        record_step(
            session,
            organization_id=UUID(payload["organization_id"]),
            execution_id=UUID(payload["execution_id"]),
            step_key=payload["step_key"],
            step_type=payload["step_type"],
            status="failed",
            error_detail=payload.get("error_detail"),
            attempt=payload.get("attempt") or 1,
        )

    _run(payload["organization_id"], inner)
