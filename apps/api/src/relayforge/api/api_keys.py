from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from relayforge.db import get_db
from relayforge.deps import AuthContext, require_org_permission
from relayforge.errors import AppError
from relayforge.schemas import (
    APIKeyCreateRequest,
    APIKeyResponse,
    ServiceAccountCreateRequest,
    ServiceAccountResponse,
)
from relayforge.services import api_keys as api_key_service

router = APIRouter(tags=["api-keys"])


@router.get("/api/v1/api-keys", response_model=list[APIKeyResponse])
def list_keys(
    context: AuthContext = Depends(require_org_permission("api_keys.read")),
    db: Session = Depends(get_db),
) -> list[APIKeyResponse]:
    assert context.organization_id is not None
    return api_key_service.list_api_keys(db, context.organization_id)


@router.post("/api/v1/api-keys", response_model=APIKeyResponse, status_code=201)
def create_key(
    payload: APIKeyCreateRequest,
    request: Request,
    context: AuthContext = Depends(require_org_permission("api_keys.manage")),
    db: Session = Depends(get_db),
) -> APIKeyResponse:
    if context.organization_id is None or context.user is None:
        raise AppError("forbidden", "You do not have permission to perform this action.", 403)
    return api_key_service.create_api_key(
        db,
        context.organization_id,
        context.user,
        payload,
        getattr(request.state, "request_id", None),
    )


@router.post("/api/v1/api-keys/{api_key_id}/rotate", response_model=APIKeyResponse)
def rotate_key(
    api_key_id: UUID,
    request: Request,
    context: AuthContext = Depends(require_org_permission("api_keys.manage")),
    db: Session = Depends(get_db),
) -> APIKeyResponse:
    if context.organization_id is None or context.user is None:
        raise AppError("forbidden", "You do not have permission to perform this action.", 403)
    return api_key_service.rotate_api_key(
        db,
        context.organization_id,
        api_key_id,
        context.user,
        getattr(request.state, "request_id", None),
    )


@router.delete("/api/v1/api-keys/{api_key_id}", status_code=204)
def revoke_key(
    api_key_id: UUID,
    request: Request,
    context: AuthContext = Depends(require_org_permission("api_keys.manage")),
    db: Session = Depends(get_db),
) -> None:
    if context.organization_id is None or context.user is None:
        raise AppError("forbidden", "You do not have permission to perform this action.", 403)
    api_key_service.revoke_api_key(
        db,
        context.organization_id,
        api_key_id,
        context.user,
        getattr(request.state, "request_id", None),
    )


@router.get("/api/v1/service-accounts", response_model=list[ServiceAccountResponse])
def list_accounts(
    context: AuthContext = Depends(require_org_permission("service_accounts.manage")),
    db: Session = Depends(get_db),
) -> list[ServiceAccountResponse]:
    assert context.organization_id is not None
    return api_key_service.list_service_accounts(db, context.organization_id)


@router.post("/api/v1/service-accounts", response_model=ServiceAccountResponse, status_code=201)
def create_account(
    payload: ServiceAccountCreateRequest,
    request: Request,
    context: AuthContext = Depends(require_org_permission("service_accounts.manage")),
    db: Session = Depends(get_db),
) -> ServiceAccountResponse:
    if context.organization_id is None or context.user is None:
        raise AppError("forbidden", "You do not have permission to perform this action.", 403)
    return api_key_service.create_service_account(
        db,
        context.organization_id,
        context.user,
        payload,
        getattr(request.state, "request_id", None),
    )
