from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from relayforge.db import apply_rls_context, get_db
from relayforge.deps import AuthContext, require_org_permission
from relayforge.errors import AppError
from relayforge.execution.temporal_client import signal_approval_sync
from relayforge.models import WorkflowExecution
from relayforge.schemas import ApprovalDecisionRequest
from relayforge.services import approvals as approval_service

router = APIRouter(prefix="/api/v1/approvals", tags=["approvals"])


@router.get("")
def list_approvals(
    context: AuthContext = Depends(require_org_permission("approvals.read")),
    db: Session = Depends(get_db),
    status: str | None = Query(default=None),
) -> list[dict[str, object]]:
    assert context.organization_id is not None
    return approval_service.list_approvals(db, context.organization_id, status)


@router.get("/{approval_id}")
def get_approval(
    approval_id: UUID,
    context: AuthContext = Depends(require_org_permission("approvals.read")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    assert context.organization_id is not None
    approval = approval_service.get_approval(db, context.organization_id, approval_id)
    return approval_service.to_approval_response(approval)


def _decide(
    approval_id: UUID,
    decision: str,
    payload: ApprovalDecisionRequest,
    request: Request,
    context: AuthContext,
    db: Session,
) -> dict[str, object]:
    if context.organization_id is None or context.user is None:
        raise AppError("forbidden", "You do not have permission to perform this action.", 403)
    approval, changed = approval_service.decide_approval(
        db,
        context.organization_id,
        approval_id,
        decision=decision,
        actor_user_id=context.user.id,
        comment=payload.comment,
        submitted_params=payload.action_params,
        correlation_id=getattr(request.state, "request_id", None),
    )
    response = approval_service.to_approval_response(approval)
    temporal_workflow_id = None
    if changed:
        execution = db.get(WorkflowExecution, approval.execution_id)
        if execution is None:
            raise AppError("not_found", "Workflow execution not found.", 404)
        temporal_workflow_id = execution.temporal_workflow_id
        db.commit()
        db.begin()
        apply_rls_context(db, user_id=context.user.id, organization_id=context.organization_id)
        signal_approval_sync(
            temporal_workflow_id,
            {"decision": decision, "approval_id": str(approval_id), "actor_user_id": str(context.user.id)},
        )
    return response


@router.post("/{approval_id}/approve")
def approve(
    approval_id: UUID,
    payload: ApprovalDecisionRequest,
    request: Request,
    context: AuthContext = Depends(require_org_permission("approvals.decide")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return _decide(approval_id, "approved", payload, request, context, db)


@router.post("/{approval_id}/reject")
def reject(
    approval_id: UUID,
    payload: ApprovalDecisionRequest,
    request: Request,
    context: AuthContext = Depends(require_org_permission("approvals.decide")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return _decide(approval_id, "rejected", payload, request, context, db)


@router.post("/{approval_id}/request-changes")
def request_changes(
    approval_id: UUID,
    payload: ApprovalDecisionRequest,
    request: Request,
    context: AuthContext = Depends(require_org_permission("approvals.decide")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return _decide(approval_id, "changes_requested", payload, request, context, db)
