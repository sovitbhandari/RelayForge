from collections.abc import Callable
from dataclasses import dataclass
from uuid import UUID

import jwt
from fastapi import Depends, Header, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select, text
from sqlalchemy.orm import Session, joinedload

from relayforge.config import Settings, get_settings
from relayforge.db import apply_rls_context, get_db
from relayforge.errors import AppError
from relayforge.models import APIKey, Membership, Role, ServiceAccount, User
from relayforge.rbac import get_active_membership, membership_permissions, role_permissions
from relayforge.security import decode_access_token, sha256_hex, utcnow

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class AuthContext:
    user: User | None
    api_key: APIKey | None
    membership: Membership | None
    organization_id: UUID | None
    permissions: set[str]
    actor_type: str
    role_name: str | None = None
    service_account: ServiceAccount | None = None

    @property
    def actor_user_id(self) -> UUID | None:
        return self.user.id if self.user else None


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AppError("unauthenticated", "Authentication is required.", 401)
    token = credentials.credentials
    if token.startswith("rfk_"):
        raise AppError("unauthenticated", "This endpoint requires a user access token.", 401)
    try:
        payload = decode_access_token(settings, token)
    except jwt.PyJWTError as exc:
        raise AppError("unauthenticated", "Invalid or expired access token.", 401) from exc
    if payload.get("typ") != "access":
        raise AppError("unauthenticated", "Invalid or expired access token.", 401)
    user_id = UUID(payload["sub"])
    apply_rls_context(db, user_id=user_id)
    user = db.get(User, user_id)
    if user is None or user.status != "active":
        raise AppError("unauthenticated", "Invalid or expired access token.", 401)
    request.state.user_id = user.id
    return user


def get_optional_organization_id(
    x_organization_id: str | None = Header(default=None, alias="X-Organization-Id"),
) -> UUID | None:
    if not x_organization_id:
        return None
    try:
        return UUID(x_organization_id)
    except ValueError as exc:
        raise AppError("invalid_organization", "X-Organization-Id must be a UUID.", 400) from exc


def authenticate_api_key(db: Session, raw_key: str) -> APIKey:
    row = (
        db.execute(text("SELECT * FROM app.lookup_api_key(:key_hash)"), {"key_hash": sha256_hex(raw_key)})
        .mappings()
        .first()
    )
    now = utcnow()
    if row is None or row["revoked_at"] is not None:
        raise AppError("unauthenticated", "Invalid API key.", 401)
    if row["expires_at"] is not None and row["expires_at"] <= now:
        raise AppError("unauthenticated", "Invalid API key.", 401)
    apply_rls_context(db, organization_id=row["organization_id"])
    key = db.scalar(select(APIKey).options(joinedload(APIKey.role)).where(APIKey.id == row["id"]))
    if key is None:
        raise AppError("unauthenticated", "Invalid API key.", 401)
    key.last_used_at = now
    db.flush()
    return key


def _api_key_context(db: Session, request: Request, raw_key: str, organization_id: UUID | None) -> AuthContext:
    api_key = authenticate_api_key(db, raw_key)
    if organization_id is not None and organization_id != api_key.organization_id:
        raise AppError("not_found", "Organization not found.", 404)
    apply_rls_context(db, organization_id=api_key.organization_id)
    service_account = None
    role: Role = api_key.role
    actor_type = "api_key"
    if api_key.service_account_id is not None:
        service_account = db.scalar(
            select(ServiceAccount)
            .options(joinedload(ServiceAccount.role))
            .where(
                ServiceAccount.id == api_key.service_account_id,
                ServiceAccount.organization_id == api_key.organization_id,
            )
        )
        if service_account is None or service_account.status != "active":
            raise AppError("unauthenticated", "Invalid API key.", 401)
        role = service_account.role
        actor_type = "service_account"
    permissions = role_permissions(db, role.id) & set(api_key.scopes)
    request.state.organization_id = api_key.organization_id
    request.state.api_key_id = api_key.id
    return AuthContext(
        user=None,
        api_key=api_key,
        membership=None,
        organization_id=api_key.organization_id,
        permissions=permissions,
        actor_type=actor_type,
        role_name=role.name,
        service_account=service_account,
    )


def require_organization(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    organization_id: UUID | None = Depends(get_optional_organization_id),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthContext:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AppError("unauthenticated", "Authentication is required.", 401)
    token = credentials.credentials
    if token.startswith("rfk_"):
        return _api_key_context(db, request, token, organization_id)
    user = get_current_user(request, credentials, db, settings)
    if organization_id is None:
        raise AppError("organization_required", "X-Organization-Id is required.", 400)
    membership = get_active_membership(db, user.id, organization_id)
    if membership is None:
        raise AppError("not_found", "Organization not found.", 404)
    apply_rls_context(db, user_id=user.id, organization_id=organization_id)
    request.state.organization_id = organization_id
    return AuthContext(
        user=user,
        api_key=None,
        membership=membership,
        organization_id=organization_id,
        permissions=membership_permissions(db, membership),
        actor_type="user",
        role_name=membership.role.name,
    )


def require_org_permission(permission: str) -> Callable[..., AuthContext]:
    def dependency(context: AuthContext = Depends(require_organization)) -> AuthContext:
        if permission not in context.permissions:
            raise AppError("forbidden", "You do not have permission to perform this action.", 403)
        return context

    return dependency
