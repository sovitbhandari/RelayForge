from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from relayforge.db import get_db
from relayforge.deps import AuthContext, require_org_permission
from relayforge.errors import AppError
from relayforge.schemas import MembershipCreateRequest, MembershipResponse, MembershipUpdateRequest
from relayforge.services import memberships as membership_service

router = APIRouter(prefix="/api/v1/memberships", tags=["memberships"])


@router.get("", response_model=list[MembershipResponse])
def list_memberships(
    context: AuthContext = Depends(require_org_permission("memberships.read")),
    db: Session = Depends(get_db),
) -> list[MembershipResponse]:
    assert context.organization_id is not None
    return membership_service.list_memberships(db, context.organization_id)


@router.post("", response_model=MembershipResponse, status_code=201)
def add_membership(
    payload: MembershipCreateRequest,
    request: Request,
    context: AuthContext = Depends(require_org_permission("memberships.manage")),
    db: Session = Depends(get_db),
) -> MembershipResponse:
    if context.organization_id is None or context.user is None:
        raise AppError("forbidden", "You do not have permission to perform this action.", 403)
    return membership_service.add_member(
        db,
        context.organization_id,
        context.user,
        payload,
        getattr(request.state, "request_id", None),
    )


@router.patch("/{membership_id}", response_model=MembershipResponse)
def update_membership(
    membership_id: UUID,
    payload: MembershipUpdateRequest,
    request: Request,
    context: AuthContext = Depends(require_org_permission("memberships.manage")),
    db: Session = Depends(get_db),
) -> MembershipResponse:
    if context.organization_id is None or context.user is None:
        raise AppError("forbidden", "You do not have permission to perform this action.", 403)
    return membership_service.update_member(
        db,
        context.organization_id,
        membership_id,
        context.user,
        payload,
        getattr(request.state, "request_id", None),
    )


@router.delete("/{membership_id}", status_code=204)
def delete_membership(
    membership_id: UUID,
    request: Request,
    context: AuthContext = Depends(require_org_permission("memberships.manage")),
    db: Session = Depends(get_db),
) -> None:
    if context.organization_id is None or context.user is None:
        raise AppError("forbidden", "You do not have permission to perform this action.", 403)
    membership_service.remove_member(
        db,
        context.organization_id,
        membership_id,
        context.user,
        getattr(request.state, "request_id", None),
    )
