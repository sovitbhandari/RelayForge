from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from relayforge.db import get_db
from relayforge.deps import AuthContext, require_org_permission
from relayforge.models import APIKey, ApprovalRequest, AuditRecord, Membership, WorkflowExecution

router = APIRouter(prefix="/api/v1/overview", tags=["overview"])


@router.get("")
def overview(
    context: AuthContext = Depends(require_org_permission("organization.read")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    assert context.organization_id is not None
    member_count = int(
        db.scalar(
            select(func.count()).select_from(Membership).where(
                Membership.organization_id == context.organization_id,
                Membership.status == "active",
            )
        )
        or 0
    )
    api_key_count = int(
        db.scalar(
            select(func.count()).select_from(APIKey).where(
                APIKey.organization_id == context.organization_id,
                APIKey.revoked_at.is_(None),
            )
        )
        or 0
    )
    recent_audit = int(
        db.scalar(
            select(func.count()).select_from(AuditRecord).where(
                AuditRecord.organization_id == context.organization_id
            )
        )
        or 0
    )
    execution_count = int(
        db.scalar(
            select(func.count()).select_from(WorkflowExecution).where(
                WorkflowExecution.organization_id == context.organization_id
            )
        )
        or 0
    )
    pending_approvals = int(
        db.scalar(
            select(func.count()).select_from(ApprovalRequest).where(
                ApprovalRequest.organization_id == context.organization_id,
                ApprovalRequest.status == "pending",
            )
        )
        or 0
    )
    return {
        "organization_id": str(context.organization_id),
        "member_count": member_count,
        "active_api_key_count": api_key_count,
        "audit_record_count": recent_audit,
        "workflow_executions": execution_count,
        "pending_approvals": pending_approvals,
        "integration_health": "simulated",
        "ai_usage": None,
        "notes": [
            "Northstar support integrations in this environment are simulated.",
            "AI usage is unavailable because the local demo uses a deterministic mock provider.",
            "Counts on this page are derived from the current organization's records.",
        ],
    }
