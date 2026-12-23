from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from relayforge.db import get_db
from relayforge.deps import AuthContext, require_org_permission
from relayforge.services import workflows as workflow_service

router = APIRouter(tags=["workflows"])


@router.get("/api/v1/workflows")
def list_workflows(
    context: AuthContext = Depends(require_org_permission("workflows.read")),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    assert context.organization_id is not None
    return workflow_service.list_definitions(db, context.organization_id)


@router.get("/api/v1/workflows/{definition_id}")
def get_workflow(
    definition_id: UUID,
    context: AuthContext = Depends(require_org_permission("workflows.read")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    assert context.organization_id is not None
    return workflow_service.get_definition(db, context.organization_id, definition_id)


@router.get("/api/v1/executions")
def list_executions(
    context: AuthContext = Depends(require_org_permission("executions.read")),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    assert context.organization_id is not None
    return workflow_service.list_executions(db, context.organization_id)


@router.get("/api/v1/executions/{execution_id}")
def get_execution(
    execution_id: UUID,
    context: AuthContext = Depends(require_org_permission("executions.read")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    assert context.organization_id is not None
    return workflow_service.get_execution(db, context.organization_id, execution_id)
