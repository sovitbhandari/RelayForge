from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from relayforge.audit import write_audit
from relayforge.errors import AppError
from relayforge.models import Membership, Role, User
from relayforge.rbac import get_role_by_name
from relayforge.schemas import MembershipCreateRequest, MembershipResponse, MembershipUpdateRequest
from relayforge.services.auth import normalize_email


def to_membership_response(membership: Membership) -> MembershipResponse:
    return MembershipResponse(
        id=membership.id,
        organization_id=membership.organization_id,
        user_id=membership.user_id,
        email=membership.user.email,
        display_name=membership.user.display_name,
        role=membership.role.name,
        status=membership.status,
        created_at=membership.created_at,
    )


def list_memberships(session: Session, organization_id: UUID) -> list[MembershipResponse]:
    memberships = session.scalars(
        select(Membership)
        .options(joinedload(Membership.user), joinedload(Membership.role))
        .where(Membership.organization_id == organization_id)
        .order_by(Membership.created_at)
    ).unique().all()
    return [to_membership_response(membership) for membership in memberships]


def _owner_count(session: Session, organization_id: UUID) -> int:
    return int(
        session.scalar(
            select(func.count())
            .select_from(Membership)
            .join(Role, Role.id == Membership.role_id)
            .where(
                Membership.organization_id == organization_id,
                Membership.status == "active",
                Role.name == "Owner",
            )
        )
        or 0
    )


def add_member(
    session: Session,
    organization_id: UUID,
    actor: User,
    payload: MembershipCreateRequest,
    correlation_id: str | None,
) -> MembershipResponse:
    user = session.scalar(select(User).where(User.email == normalize_email(payload.email)))
    if user is None:
        raise AppError("not_found", "No user exists with that email.", 404)
    existing = session.scalar(
        select(Membership).where(
            Membership.organization_id == organization_id,
            Membership.user_id == user.id,
        )
    )
    if existing is not None:
        raise AppError("conflict", "That user is already a member of this organization.", 409)
    role = get_role_by_name(session, payload.role)
    if role.name == "Owner":
        actor_membership = session.scalar(
            select(Membership).options(joinedload(Membership.role)).where(
                Membership.organization_id == organization_id,
                Membership.user_id == actor.id,
                Membership.status == "active",
            )
        )
        if actor_membership is None or actor_membership.role.name != "Owner":
            raise AppError("forbidden", "Only an owner can grant the Owner role.", 403)
    membership = Membership(
        organization_id=organization_id,
        user_id=user.id,
        role_id=role.id,
        status="active",
    )
    session.add(membership)
    session.flush()
    membership.user = user
    membership.role = role
    write_audit(
        session,
        action="membership.create",
        resource_type="membership",
        resource_id=str(membership.id),
        outcome="success",
        organization_id=organization_id,
        actor_user_id=actor.id,
        correlation_id=correlation_id,
        metadata={"email": user.email, "role": role.name},
    )
    return to_membership_response(membership)


def update_member(
    session: Session,
    organization_id: UUID,
    membership_id: UUID,
    actor: User,
    payload: MembershipUpdateRequest,
    correlation_id: str | None,
) -> MembershipResponse:
    membership = session.scalar(
        select(Membership)
        .options(joinedload(Membership.user), joinedload(Membership.role))
        .where(Membership.id == membership_id, Membership.organization_id == organization_id)
    )
    if membership is None:
        raise AppError("not_found", "Membership not found.", 404)
    new_role = get_role_by_name(session, payload.role)
    actor_membership = session.scalar(
        select(Membership).options(joinedload(Membership.role)).where(
            Membership.organization_id == organization_id,
            Membership.user_id == actor.id,
            Membership.status == "active",
        )
    )
    if actor_membership is None:
        raise AppError("forbidden", "You do not have permission to perform this action.", 403)
    if (membership.role.name == "Owner" or new_role.name == "Owner") and actor_membership.role.name != "Owner":
        raise AppError("forbidden", "Only an owner can change Owner memberships.", 403)
    if membership.role.name == "Owner" and new_role.name != "Owner" and _owner_count(session, organization_id) <= 1:
        raise AppError("conflict", "The last owner cannot be demoted.", 409)
    membership.role_id = new_role.id
    membership.role = new_role
    session.flush()
    write_audit(
        session,
        action="membership.update",
        resource_type="membership",
        resource_id=str(membership.id),
        outcome="success",
        organization_id=organization_id,
        actor_user_id=actor.id,
        correlation_id=correlation_id,
        metadata={"role": new_role.name},
    )
    return to_membership_response(membership)


def remove_member(
    session: Session,
    organization_id: UUID,
    membership_id: UUID,
    actor: User,
    correlation_id: str | None,
) -> None:
    membership = session.scalar(
        select(Membership)
        .options(joinedload(Membership.role))
        .where(Membership.id == membership_id, Membership.organization_id == organization_id)
    )
    if membership is None:
        raise AppError("not_found", "Membership not found.", 404)
    actor_membership = session.scalar(
        select(Membership).options(joinedload(Membership.role)).where(
            Membership.organization_id == organization_id,
            Membership.user_id == actor.id,
            Membership.status == "active",
        )
    )
    if actor_membership is None:
        raise AppError("forbidden", "You do not have permission to perform this action.", 403)
    if membership.role.name == "Owner" and actor_membership.role.name != "Owner":
        raise AppError("forbidden", "Only an owner can remove an Owner membership.", 403)
    if membership.role.name == "Owner" and _owner_count(session, organization_id) <= 1:
        raise AppError("conflict", "The last owner cannot be removed.", 409)
    session.delete(membership)
    write_audit(
        session,
        action="membership.delete",
        resource_type="membership",
        resource_id=str(membership_id),
        outcome="success",
        organization_id=organization_id,
        actor_user_id=actor.id,
        correlation_id=correlation_id,
    )
