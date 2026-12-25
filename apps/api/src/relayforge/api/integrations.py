from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, File, Request, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from relayforge.db import get_db
from relayforge.deps import AuthContext, require_org_permission
from relayforge.services import integrations as integration_service

router = APIRouter(prefix="/api/v1", tags=["integrations"])


class CredentialCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    auth_type: str
    backend: str = "encrypted"
    payload: dict[str, str] | None = None
    env_mapping: dict[str, str] | None = None


class CredentialUpdateRequest(BaseModel):
    payload: dict[str, str]


class IntegrationCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    connector_type: str
    config: dict[str, Any] = Field(default_factory=dict)
    credential_id: UUID | None = None


class MappingRequest(BaseModel):
    domain: str
    mapping: dict[str, Any]


class SyncRequest(BaseModel):
    mode: str = "incremental"
    resource: str


@router.get("/connectors")
def list_connectors(_: AuthContext = Depends(require_org_permission("integrations.read"))) -> dict[str, object]:
    return {"items": integration_service.catalog()}


@router.get("/credentials")
def list_credentials(
    context: AuthContext = Depends(require_org_permission("integrations.read")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    assert context.organization_id is not None
    return {"items": integration_service.list_credentials(db, context.organization_id)}


@router.post("/credentials", status_code=201)
def create_credential(
    payload: CredentialCreateRequest,
    context: AuthContext = Depends(require_org_permission("integrations.manage")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    assert context.organization_id is not None
    return integration_service.create_credential(
        db,
        context.organization_id,
        name=payload.name,
        auth_type=payload.auth_type,
        payload=payload.payload,
        backend=payload.backend,
        env_mapping=payload.env_mapping,
        actor_user_id=context.actor_user_id,
    )


@router.patch("/credentials/{credential_id}")
def update_credential(
    credential_id: UUID,
    payload: CredentialUpdateRequest,
    context: AuthContext = Depends(require_org_permission("integrations.manage")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    assert context.organization_id is not None
    return integration_service.update_credential(
        db, context.organization_id, credential_id, payload.payload, context.actor_user_id
    )


@router.post("/credentials/{credential_id}/revoke")
def revoke_credential(
    credential_id: UUID,
    context: AuthContext = Depends(require_org_permission("integrations.manage")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    assert context.organization_id is not None
    return integration_service.revoke_credential(db, context.organization_id, credential_id, context.actor_user_id)


@router.get("/integrations/metrics")
def integration_metrics(
    context: AuthContext = Depends(require_org_permission("integrations.read")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    from sqlalchemy import func, select

    from relayforge.models import ConnectorMetric

    assert context.organization_id is not None
    rows = db.execute(
        select(
            ConnectorMetric.operation,
            ConnectorMetric.outcome,
            func.count().label("total"),
            func.avg(ConnectorMetric.latency_ms).label("avg_latency_ms"),
            func.sum(ConnectorMetric.record_count).label("records"),
        )
        .where(ConnectorMetric.organization_id == context.organization_id)
        .group_by(ConnectorMetric.operation, ConnectorMetric.outcome)
    ).all()
    return {
        "items": [
            {
                "operation": row.operation,
                "outcome": row.outcome,
                "count": int(row.total),
                "avg_latency_ms": float(row.avg_latency_ms or 0),
                "records": int(row.records or 0),
            }
            for row in rows
        ]
    }


@router.get("/integrations")
def list_integrations(
    context: AuthContext = Depends(require_org_permission("integrations.read")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    assert context.organization_id is not None
    return {"items": integration_service.list_integrations(db, context.organization_id)}


@router.post("/integrations", status_code=201)
def create_integration(
    payload: IntegrationCreateRequest,
    context: AuthContext = Depends(require_org_permission("integrations.manage")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    assert context.organization_id is not None
    return integration_service.create_integration(
        db,
        context.organization_id,
        name=payload.name,
        connector_type=payload.connector_type,
        config=payload.config,
        credential_id=payload.credential_id,
        actor_user_id=context.actor_user_id,
    )


@router.get("/integrations/{integration_id}")
def get_integration(
    integration_id: UUID,
    context: AuthContext = Depends(require_org_permission("integrations.read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    assert context.organization_id is not None
    from relayforge.connectors.runtime import load_integration, public_integration

    return public_integration(load_integration(db, context.organization_id, integration_id))


@router.post("/integrations/{integration_id}/test")
def test_integration(
    integration_id: UUID,
    context: AuthContext = Depends(require_org_permission("integrations.manage")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    assert context.organization_id is not None
    return integration_service.test_integration(db, context.organization_id, integration_id)


@router.post("/integrations/{integration_id}/discover")
def discover_integration(
    integration_id: UUID,
    context: AuthContext = Depends(require_org_permission("integrations.read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    assert context.organization_id is not None
    return integration_service.discover_integration(db, context.organization_id, integration_id)


@router.post("/integrations/{integration_id}/enable")
def enable_integration(
    integration_id: UUID,
    context: AuthContext = Depends(require_org_permission("integrations.manage")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    assert context.organization_id is not None
    return integration_service.set_enabled(db, context.organization_id, integration_id, True, context.actor_user_id)


@router.post("/integrations/{integration_id}/disable")
def disable_integration(
    integration_id: UUID,
    context: AuthContext = Depends(require_org_permission("integrations.manage")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    assert context.organization_id is not None
    return integration_service.set_enabled(db, context.organization_id, integration_id, False, context.actor_user_id)


@router.post("/integrations/{integration_id}/mappings")
def save_mapping(
    integration_id: UUID,
    payload: MappingRequest,
    context: AuthContext = Depends(require_org_permission("integrations.manage")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    assert context.organization_id is not None
    return integration_service.save_mapping(
        db, context.organization_id, integration_id, payload.domain, payload.mapping
    )


@router.post("/integrations/{integration_id}/csv")
async def upload_csv(
    integration_id: UUID,
    context: AuthContext = Depends(require_org_permission("integrations.manage")),
    db: Session = Depends(get_db),
    file: UploadFile = File(...),
) -> dict[str, Any]:
    assert context.organization_id is not None
    payload = await file.read()
    return integration_service.upload_csv(db, context.organization_id, integration_id, payload)


@router.get("/integrations/{integration_id}/mappings")
def list_mappings(
    integration_id: UUID,
    context: AuthContext = Depends(require_org_permission("integrations.read")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    assert context.organization_id is not None
    return {"items": integration_service.list_mappings(db, context.organization_id, integration_id)}


@router.get("/integrations/{integration_id}/records")
def list_records(
    integration_id: UUID,
    context: AuthContext = Depends(require_org_permission("integrations.read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    assert context.organization_id is not None
    return integration_service.list_normalized_records(db, context.organization_id, integration_id)


@router.get("/integrations/{integration_id}/health")
def integration_health(
    integration_id: UUID,
    context: AuthContext = Depends(require_org_permission("integrations.read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    assert context.organization_id is not None
    return integration_service.integration_health(db, context.organization_id, integration_id)


@router.get("/integrations/{integration_id}/preview")
def preview_integration(
    integration_id: UUID,
    context: AuthContext = Depends(require_org_permission("integrations.read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    assert context.organization_id is not None
    return integration_service.preview_integration(db, context.organization_id, integration_id)


@router.post("/integrations/{integration_id}/sync", status_code=202)
def start_sync(
    integration_id: UUID,
    payload: SyncRequest,
    request: Request,
    context: AuthContext = Depends(require_org_permission("integrations.manage")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    assert context.organization_id is not None
    return integration_service.start_sync(
        db,
        context.organization_id,
        integration_id,
        mode=payload.mode,
        resource=payload.resource,
        correlation_id=getattr(request.state, "request_id", "sync"),
    )


@router.get("/sync-jobs")
def list_sync_jobs(
    context: AuthContext = Depends(require_org_permission("integrations.read")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    assert context.organization_id is not None
    return {"items": integration_service.list_sync_jobs(db, context.organization_id)}


@router.post("/sync-jobs/{job_id}/cancel")
def cancel_sync_job(
    job_id: UUID,
    context: AuthContext = Depends(require_org_permission("integrations.manage")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    assert context.organization_id is not None
    return integration_service.cancel_sync(db, context.organization_id, job_id)
