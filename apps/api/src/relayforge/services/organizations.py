import re
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from relayforge.audit import write_audit
from relayforge.db import apply_rls_context
from relayforge.errors import AppError
from relayforge.models import Membership, Organization, User
from relayforge.rbac import get_role_by_name
from relayforge.schemas import (
    OrganizationCreateRequest,
    OrganizationResponse,
    OrganizationUpdateRequest,
)
from relayforge.services.slice_seed import ensure_support_workflow


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug[:80] or "organization"


def to_organization_response(organization: Organization, role: str | None = None) -> OrganizationResponse:
    return OrganizationResponse(
        id=organization.id,
        name=organization.name,
        slug=organization.slug,
        status=organization.status,
        created_at=organization.created_at,
        role=role,
    )


def list_user_organizations(session: Session, user: User) -> list[OrganizationResponse]:
    memberships = session.scalars(
        select(Membership)
        .options(joinedload(Membership.organization), joinedload(Membership.role))
        .where(Membership.user_id == user.id, Membership.status == "active")
    ).unique().all()
    results = [
        to_organization_response(membership.organization, membership.role.name)
        for membership in memberships
    ]
    results.sort(key=lambda item: item.name.lower())
    return results


def create_organization(
    session: Session,
    user: User,
    payload: OrganizationCreateRequest,
    correlation_id: str | None,
) -> OrganizationResponse:
    slug = payload.slug or slugify(payload.name)
    organization = Organization(id=uuid4(), name=payload.name.strip(), slug=slug)
    apply_rls_context(session, user_id=user.id, organization_id=organization.id)
    session.add(organization)
    try:
        with session.begin_nested():
            session.flush()
    except IntegrityError as exc:
        raise AppError("conflict", "An organization with this slug already exists.", 409) from exc
    owner = get_role_by_name(session, "Owner")
    membership = Membership(
        organization_id=organization.id,
        user_id=user.id,
        role_id=owner.id,
        status="active",
    )
    session.add(membership)
    session.flush()
    ensure_support_workflow(session, organization.id)
    write_audit(
        session,
        action="organization.create",
        resource_type="organization",
        resource_id=str(organization.id),
        outcome="success",
        organization_id=organization.id,
        actor_user_id=user.id,
        correlation_id=correlation_id,
        metadata={"slug": organization.slug},
    )
    return to_organization_response(organization, "Owner")


def get_organization_for_member(session: Session, organization_id: UUID, role_name: str) -> OrganizationResponse:
    organization = session.get(Organization, organization_id)
    if organization is None:
        raise AppError("not_found", "Organization not found.", 404)
    return to_organization_response(organization, role_name)


def update_organization(
    session: Session,
    organization_id: UUID,
    user: User,
    payload: OrganizationUpdateRequest,
    correlation_id: str | None,
) -> OrganizationResponse:
    organization = session.get(Organization, organization_id)
    if organization is None:
        raise AppError("not_found", "Organization not found.", 404)
    if payload.name is not None:
        organization.name = payload.name.strip()
    session.flush()
    write_audit(
        session,
        action="organization.update",
        resource_type="organization",
        resource_id=str(organization.id),
        outcome="success",
        organization_id=organization.id,
        actor_user_id=user.id,
        correlation_id=correlation_id,
    )
    return to_organization_response(organization)


def count_members(session: Session, organization_id: UUID) -> int:
    return int(
        session.scalar(
            select(func.count()).select_from(Membership).where(
                Membership.organization_id == organization_id,
                Membership.status == "active",
            )
        )
        or 0
    )
