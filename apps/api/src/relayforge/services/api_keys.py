from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from relayforge.audit import write_audit
from relayforge.errors import AppError
from relayforge.models import APIKey, Membership, ServiceAccount, User
from relayforge.rbac import (
    PHASE1_PERMISSIONS,
    RESERVED_PERMISSIONS,
    get_role_by_name,
    membership_permissions,
    role_permissions,
)
from relayforge.schemas import (
    APIKeyCreateRequest,
    APIKeyResponse,
    ServiceAccountCreateRequest,
    ServiceAccountResponse,
)
from relayforge.security import generate_api_key, utcnow

KNOWN_SCOPES = set(PHASE1_PERMISSIONS) | set(RESERVED_PERMISSIONS)


def to_api_key_response(api_key: APIKey, secret: str | None = None) -> APIKeyResponse:
    return APIKeyResponse(
        id=api_key.id,
        organization_id=api_key.organization_id,
        name=api_key.name,
        key_prefix=api_key.key_prefix,
        scopes=list(api_key.scopes),
        role=api_key.role.name,
        expires_at=api_key.expires_at,
        last_used_at=api_key.last_used_at,
        revoked_at=api_key.revoked_at,
        created_at=api_key.created_at,
        secret=secret,
    )


def list_api_keys(session: Session, organization_id: UUID) -> list[APIKeyResponse]:
    keys = session.scalars(
        select(APIKey)
        .options(joinedload(APIKey.role))
        .where(APIKey.organization_id == organization_id)
        .order_by(APIKey.created_at.desc())
    ).unique().all()
    return [to_api_key_response(key) for key in keys]


def create_api_key(
    session: Session,
    organization_id: UUID,
    actor: User,
    payload: APIKeyCreateRequest,
    correlation_id: str | None,
) -> APIKeyResponse:
    unknown = [scope for scope in payload.scopes if scope not in KNOWN_SCOPES]
    if unknown:
        raise AppError("invalid_scope", "One or more API key scopes are not recognized.", 400, {"scopes": unknown})
    if payload.expires_at is not None and payload.expires_at <= utcnow():
        raise AppError("invalid_expiry", "API key expiration must be in the future.", 400)
    role = get_role_by_name(session, payload.role)
    actor_membership = session.scalar(
        select(Membership).where(
            Membership.organization_id == organization_id,
            Membership.user_id == actor.id,
            Membership.status == "active",
        )
    )
    if actor_membership is None:
        raise AppError("forbidden", "You do not have permission to perform this action.", 403)
    actor_permissions = membership_permissions(session, actor_membership)
    requested_permissions = role_permissions(session, role.id)
    if role.name == "Owner" and actor_membership.role_id != role.id:
        raise AppError("forbidden", "API keys cannot be granted a role above the creator.", 403)
    if not requested_permissions.issubset(actor_permissions):
        raise AppError("forbidden", "API keys cannot be granted a role above the creator.", 403)
    if not set(payload.scopes).issubset(actor_permissions):
        raise AppError("forbidden", "API key scopes cannot exceed the creator's permissions.", 403)
    if payload.service_account_id is not None:
        account = session.get(ServiceAccount, payload.service_account_id)
        if account is None or account.organization_id != organization_id:
            raise AppError("not_found", "Service account not found.", 404)
        if account.status != "active":
            raise AppError("conflict", "Service account is not active.", 409)
    raw, prefix, key_hash = generate_api_key()
    api_key = APIKey(
        organization_id=organization_id,
        name=payload.name.strip(),
        key_prefix=prefix,
        key_hash=key_hash,
        scopes=payload.scopes,
        role_id=role.id,
        created_by_user_id=actor.id,
        service_account_id=payload.service_account_id,
        expires_at=payload.expires_at,
    )
    session.add(api_key)
    session.flush()
    api_key.role = role
    write_audit(
        session,
        action="api_key.create",
        resource_type="api_key",
        resource_id=str(api_key.id),
        outcome="success",
        organization_id=organization_id,
        actor_user_id=actor.id,
        correlation_id=correlation_id,
        metadata={"name": api_key.name, "prefix": prefix, "role": role.name},
    )
    return to_api_key_response(api_key, secret=raw)


def rotate_api_key(
    session: Session,
    organization_id: UUID,
    api_key_id: UUID,
    actor: User,
    correlation_id: str | None,
) -> APIKeyResponse:
    api_key = session.scalar(
        select(APIKey)
        .options(joinedload(APIKey.role))
        .where(APIKey.id == api_key_id, APIKey.organization_id == organization_id)
    )
    if api_key is None or api_key.revoked_at is not None:
        raise AppError("not_found", "API key not found.", 404)
    raw, prefix, key_hash = generate_api_key()
    api_key.key_prefix = prefix
    api_key.key_hash = key_hash
    session.flush()
    write_audit(
        session,
        action="api_key.rotate",
        resource_type="api_key",
        resource_id=str(api_key.id),
        outcome="success",
        organization_id=organization_id,
        actor_user_id=actor.id,
        correlation_id=correlation_id,
        metadata={"prefix": prefix},
    )
    return to_api_key_response(api_key, secret=raw)


def revoke_api_key(
    session: Session,
    organization_id: UUID,
    api_key_id: UUID,
    actor: User,
    correlation_id: str | None,
) -> None:
    api_key = session.scalar(
        select(APIKey).where(APIKey.id == api_key_id, APIKey.organization_id == organization_id)
    )
    if api_key is None:
        raise AppError("not_found", "API key not found.", 404)
    if api_key.revoked_at is None:
        api_key.revoked_at = utcnow()
    write_audit(
        session,
        action="api_key.revoke",
        resource_type="api_key",
        resource_id=str(api_key.id),
        outcome="success",
        organization_id=organization_id,
        actor_user_id=actor.id,
        correlation_id=correlation_id,
    )


def list_service_accounts(session: Session, organization_id: UUID) -> list[ServiceAccountResponse]:
    accounts = session.scalars(
        select(ServiceAccount)
        .options(joinedload(ServiceAccount.role))
        .where(ServiceAccount.organization_id == organization_id)
        .order_by(ServiceAccount.created_at)
    ).unique().all()
    return [
        ServiceAccountResponse(
            id=account.id,
            organization_id=account.organization_id,
            name=account.name,
            role=account.role.name,
            status=account.status,
            created_at=account.created_at,
        )
        for account in accounts
    ]


def create_service_account(
    session: Session,
    organization_id: UUID,
    actor: User,
    payload: ServiceAccountCreateRequest,
    correlation_id: str | None,
) -> ServiceAccountResponse:
    existing = session.scalar(
        select(ServiceAccount).where(
            ServiceAccount.organization_id == organization_id,
            ServiceAccount.name == payload.name.strip(),
        )
    )
    if existing is not None:
        raise AppError("conflict", "A service account with this name already exists.", 409)
    role = get_role_by_name(session, payload.role)
    actor_membership = session.scalar(
        select(Membership).where(
            Membership.organization_id == organization_id,
            Membership.user_id == actor.id,
            Membership.status == "active",
        )
    )
    if actor_membership is None:
        raise AppError("forbidden", "You do not have permission to perform this action.", 403)
    if not role_permissions(session, role.id).issubset(membership_permissions(session, actor_membership)):
        raise AppError("forbidden", "Service accounts cannot be granted a role above the creator.", 403)
    account = ServiceAccount(
        organization_id=organization_id,
        name=payload.name.strip(),
        role_id=role.id,
        created_by_user_id=actor.id,
    )
    session.add(account)
    session.flush()
    write_audit(
        session,
        action="service_account.create",
        resource_type="service_account",
        resource_id=str(account.id),
        outcome="success",
        organization_id=organization_id,
        actor_user_id=actor.id,
        correlation_id=correlation_id,
        metadata={"name": account.name, "role": role.name},
    )
    return ServiceAccountResponse(
        id=account.id,
        organization_id=account.organization_id,
        name=account.name,
        role=role.name,
        status=account.status,
        created_at=account.created_at,
    )
