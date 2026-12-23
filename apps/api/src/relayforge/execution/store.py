from datetime import timedelta
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from relayforge.audit import write_audit
from relayforge.config import get_settings
from relayforge.db import apply_rls_context
from relayforge.errors import AppError
from relayforge.hashing import canonical_hash
from relayforge.models import (
    ActionExecution,
    ApprovalRequest,
    Event,
    StepExecution,
    WorkflowExecution,
)
from relayforge.security import utcnow


def tenant_session(session: Session, organization_id: UUID) -> None:
    apply_rls_context(session, organization_id=organization_id)


def upsert_execution(
    session: Session,
    *,
    organization_id: UUID,
    definition_id: UUID,
    version_id: UUID,
    event_id: UUID,
    temporal_workflow_id: str,
    correlation_id: str,
    input_json: dict[str, Any],
) -> WorkflowExecution:
    existing = session.scalar(
        select(WorkflowExecution).where(
            WorkflowExecution.organization_id == organization_id,
            WorkflowExecution.temporal_workflow_id == temporal_workflow_id,
        )
    )
    if existing is not None:
        return existing
    execution = WorkflowExecution(
        id=uuid4(),
        organization_id=organization_id,
        definition_id=definition_id,
        version_id=version_id,
        event_id=event_id,
        temporal_workflow_id=temporal_workflow_id,
        status="running",
        correlation_id=correlation_id,
        input_json=input_json,
        started_at=utcnow(),
    )
    session.add(execution)
    event = session.get(Event, event_id)
    if event is not None:
        event.processing_status = "processing"
    session.flush()
    return execution


def record_step(
    session: Session,
    *,
    organization_id: UUID,
    execution_id: UUID,
    step_key: str,
    step_type: str,
    status: str,
    input_json: dict[str, Any] | None = None,
    output_json: dict[str, Any] | None = None,
    error_detail: str | None = None,
    attempt: int = 1,
) -> StepExecution:
    step = session.scalar(
        select(StepExecution).where(
            StepExecution.execution_id == execution_id,
            StepExecution.step_key == step_key,
            StepExecution.organization_id == organization_id,
        )
    )
    now = utcnow()
    if step is None:
        step = StepExecution(
            organization_id=organization_id,
            execution_id=execution_id,
            step_key=step_key,
            step_type=step_type,
            status=status,
            attempt=attempt,
            input_json=input_json or {},
            started_at=now,
        )
        session.add(step)
    else:
        step.status = status
        step.attempt = attempt
        if input_json is not None:
            step.input_json = input_json
    if output_json is not None:
        step.output_json = output_json
    if error_detail is not None:
        step.error_detail = error_detail
    if status in {"succeeded", "failed", "rejected", "expired"}:
        step.completed_at = now
    session.flush()
    return step


def create_approval(
    session: Session,
    *,
    organization_id: UUID,
    execution_id: UUID,
    investigation: dict[str, Any],
    correlation_id: str,
) -> ApprovalRequest:
    existing = session.scalar(
        select(ApprovalRequest).where(
            ApprovalRequest.organization_id == organization_id,
            ApprovalRequest.execution_id == execution_id,
        )
    )
    if existing is not None:
        return existing
    proposed = investigation["proposed_action"]
    params = dict(proposed["parameters"])
    approval = ApprovalRequest(
        organization_id=organization_id,
        execution_id=execution_id,
        action_type=proposed["action_type"],
        action_params=params,
        action_params_hash=canonical_hash(params),
        target_resource=proposed["target_resource"],
        evidence=list(investigation.get("evidence") or []),
        explanation=str(investigation.get("investigation_summary") or ""),
        risk_classification="sensitive",
        required_permission="approvals.decide",
        status="pending",
        expires_at=utcnow() + timedelta(seconds=get_settings().approval_ttl_seconds),
    )
    session.add(approval)
    execution = session.get(WorkflowExecution, execution_id)
    if execution is not None:
        execution.status = "waiting_approval"
        execution.output_json = investigation
    event_id = execution.event_id if execution is not None else None
    if event_id is not None:
        event = session.get(Event, event_id)
        if event is not None:
            event.processing_status = "waiting_approval"
    session.flush()
    write_audit(
        session,
        action="approval.create",
        resource_type="approval_request",
        resource_id=str(approval.id),
        outcome="success",
        organization_id=organization_id,
        actor_type="workflow",
        correlation_id=correlation_id,
        metadata={"execution_id": str(execution_id), "target": proposed["target_resource"]},
    )
    return approval


def complete_execution(
    session: Session,
    *,
    organization_id: UUID,
    execution_id: UUID,
    status: str,
    output: dict[str, Any] | None = None,
    error_detail: str | None = None,
    correlation_id: str | None = None,
) -> None:
    execution = session.get(WorkflowExecution, execution_id)
    if execution is None or execution.organization_id != organization_id:
        raise AppError("not_found", "Workflow execution not found.", 404)
    execution.status = status
    execution.completed_at = utcnow()
    if output is not None:
        execution.output_json = output
    if error_detail is not None:
        execution.error_detail = error_detail
    if execution.event_id is not None:
        event = session.get(Event, execution.event_id)
        if event is not None:
            event.processing_status = "completed" if status == "succeeded" else status
            event.error_detail = error_detail
    write_audit(
        session,
        action="workflow.complete",
        resource_type="workflow_execution",
        resource_id=str(execution.id),
        outcome="success" if status == "succeeded" else "failure",
        organization_id=organization_id,
        actor_type="workflow",
        correlation_id=correlation_id or execution.correlation_id,
        metadata={"status": status},
    )
    session.flush()


def get_or_create_action(
    session: Session,
    *,
    organization_id: UUID,
    execution_id: UUID,
    approval: ApprovalRequest,
) -> ActionExecution:
    action_id = f"{execution_id}:{approval.action_params_hash}"
    existing = session.scalar(
        select(ActionExecution).where(
            ActionExecution.organization_id == organization_id,
            ActionExecution.action_id == action_id,
        )
    )
    if existing is not None:
        return existing
    action = ActionExecution(
        organization_id=organization_id,
        execution_id=execution_id,
        approval_id=approval.id,
        action_id=action_id,
        idempotency_key=action_id,
        action_type=approval.action_type,
        target_resource=approval.target_resource,
        params=approval.action_params,
        params_hash=approval.action_params_hash,
        status="pending",
    )
    session.add(action)
    session.flush()
    return action
