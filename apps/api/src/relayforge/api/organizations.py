from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from relayforge.db import get_db
from relayforge.deps import AuthContext, get_current_user, require_org_permission
from relayforge.models import User
from relayforge.schemas import (
    OrganizationCreateRequest,
    OrganizationResponse,
    OrganizationUpdateRequest,
)
from relayforge.services import organizations as org_service

router = APIRouter(prefix="/api/v1/organizations", tags=["organizations"])


@router.get("", response_model=list[OrganizationResponse])
def list_organizations(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[OrganizationResponse]:
    return org_service.list_user_organizations(db, user)


@router.post("", response_model=OrganizationResponse, status_code=201)
def create_organization(
    payload: OrganizationCreateRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrganizationResponse:
    return org_service.create_organization(
        db, user, payload, getattr(request.state, "request_id", None)
    )


@router.get("/{organization_id}", response_model=OrganizationResponse)
def get_organization(
    organization_id: UUID,
    context: AuthContext = Depends(require_org_permission("organization.read")),
    db: Session = Depends(get_db),
) -> OrganizationResponse:
    if context.organization_id != organization_id:
        from relayforge.errors import AppError

        raise AppError("not_found", "Organization not found.", 404)
    return org_service.get_organization_for_member(db, organization_id, context.role_name or "")


@router.patch("/{organization_id}", response_model=OrganizationResponse)
def update_organization(
    organization_id: UUID,
    payload: OrganizationUpdateRequest,
    request: Request,
    context: AuthContext = Depends(require_org_permission("organization.update")),
    db: Session = Depends(get_db),
) -> OrganizationResponse:
    if context.organization_id != organization_id or context.user is None:
        from relayforge.errors import AppError

        raise AppError("not_found", "Organization not found.", 404)
    return org_service.update_organization(
        db,
        organization_id,
        context.user,
        payload,
        getattr(request.state, "request_id", None),
    )
