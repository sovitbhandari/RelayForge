from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from relayforge.db import get_db
from relayforge.deps import AuthContext, require_org_permission
from relayforge.models import AuditRecord
from relayforge.schemas import AuditRecordResponse

router = APIRouter(prefix="/api/v1/audit", tags=["audit"])


@router.get("", response_model=dict)
def list_audit_records(
    context: AuthContext = Depends(require_org_permission("audit.read")),
    db: Session = Depends(get_db),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    assert context.organization_id is not None
    total = int(
        db.scalar(
            select(func.count()).select_from(AuditRecord).where(
                AuditRecord.organization_id == context.organization_id
            )
        )
        or 0
    )
    records = db.scalars(
        select(AuditRecord)
        .where(AuditRecord.organization_id == context.organization_id)
        .order_by(AuditRecord.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    items = [
        AuditRecordResponse(
            id=record.id,
            organization_id=record.organization_id,
            actor_user_id=record.actor_user_id,
            actor_type=record.actor_type,
            action=record.action,
            resource_type=record.resource_type,
            resource_id=record.resource_id,
            outcome=record.outcome,
            correlation_id=record.correlation_id,
            metadata=record.metadata_json,
            created_at=record.created_at,
        )
        for record in records
    ]
    return {"items": items, "total": total, "limit": limit, "offset": offset}
