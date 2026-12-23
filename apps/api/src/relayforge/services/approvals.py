from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from relayforge.audit import write_audit
from relayforge.errors import AppError
from relayforge.hashing import canonical_hash
from relayforge.models import ApprovalRequest, WorkflowExecution
from relayforge.security import utcnow


def to_approval_response(approval: ApprovalRequest) -> dict[str, object]:
    return {
        "id": str(approval.id),
        "organization_id": str(approval.organization_id),
        "execution_id": str(approval.execution_id),
        "action_type": approval.action_type,
        "action_params": approval.action_params,
        "action_params_hash": approval.action_params_hash,
        "target_resource": approval.target_resource,
        "evidence": approval.evidence,
        "explanation": approval.explanation,
        "risk_classification": approval.risk_classification,
        "required_permission": approval.required_permission,
        "status": approval.status,
        "expires_at": approval.expires_at.isoformat(),
        "decided_by_user_id": str(approval.decided_by_user_id) if approval.decided_by_user_id else None,
        "decided_at": approval.decided_at.isoformat() if approval.decided_at else None,
        "comment": approval.comment,
        "created_at": approval.created_at.isoformat() if approval.created_at else None,
    }


def list_approvals(session: Session, organization_id: UUID, status: str | None = None) -> list[dict[str, object]]:
    statement = select(ApprovalRequest).where(ApprovalRequest.organization_id == organization_id)
    if status:
        statement = statement.where(ApprovalRequest.status == status)
    approvals = session.scalars(statement.order_by(ApprovalRequest.created_at.desc())).all()
    now = utcnow()
    results = []
    for approval in approvals:
        if approval.status == "pending" and approval.expires_at <= now:
            approval.status = "expired"
        results.append(to_approval_response(approval))
    return results


def get_approval(session: Session, organization_id: UUID, approval_id: UUID) -> ApprovalRequest:
    approval = session.scalar(
        select(ApprovalRequest).where(
            ApprovalRequest.id == approval_id,
            ApprovalRequest.organization_id == organization_id,
        )
    )
    if approval is None:
        raise AppError("not_found", "Approval request not found.", 404)
    if approval.status == "pending" and approval.expires_at <= utcnow():
        approval.status = "expired"
        session.flush()
    return approval


def decide_approval(
    session: Session,
    organization_id: UUID,
    approval_id: UUID,
    *,
    decision: str,
    actor_user_id: UUID,
    comment: str | None,
    submitted_params: dict[str, object] | None,
    correlation_id: str | None,
) -> tuple[ApprovalRequest, bool]:
    approval = get_approval(session, organization_id, approval_id)
    if approval.status == "expired":
        raise AppError("approval_expired", "This approval request has expired.", 409)
    if submitted_params is not None and canonical_hash(submitted_params) != approval.action_params_hash:
        approval.status = "invalidated"
        session.flush()
        raise AppError(
            "approval_invalidated",
            "Action parameters changed and the previous approval is no longer valid.",
            409,
        )
    if approval.status == decision:
        return approval, False
    if approval.status != "pending":
        raise AppError("conflict", "This approval request has already been decided.", 409)
    if decision not in {"approved", "rejected", "changes_requested"}:
        raise AppError("invalid_decision", "Unsupported approval decision.", 400)

    approval.status = decision
    approval.decided_by_user_id = actor_user_id
    approval.decided_at = utcnow()
    approval.comment = comment
    execution = session.get(WorkflowExecution, approval.execution_id)
    if execution is not None:
        execution.status = "running" if decision == "approved" else decision
    write_audit(
        session,
        action=f"approval.{decision}",
        resource_type="approval_request",
        resource_id=str(approval.id),
        outcome="success",
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        correlation_id=correlation_id,
        metadata={"execution_id": str(approval.execution_id), "params_hash": approval.action_params_hash},
    )
    session.flush()
    return approval, True
