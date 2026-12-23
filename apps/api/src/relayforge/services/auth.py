from datetime import timedelta
from uuid import UUID, uuid4

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from relayforge.audit import write_audit
from relayforge.config import Settings
from relayforge.errors import AppError
from relayforge.models import RefreshToken, User
from relayforge.schemas import LoginRequest, RegisterRequest, TokenResponse
from relayforge.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    sha256_hex,
    utcnow,
    verify_password,
)

GENERIC_AUTH_ERROR = "Invalid email or password."


def normalize_email(email: str) -> str:
    return email.strip().lower()


def issue_tokens(
    session: Session,
    settings: Settings,
    user: User,
    *,
    family_id: UUID | None = None,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> tuple[TokenResponse, RefreshToken]:
    raw_refresh = generate_refresh_token()
    token = RefreshToken(
        user_id=user.id,
        family_id=family_id or uuid4(),
        token_hash=sha256_hex(raw_refresh),
        expires_at=utcnow() + timedelta(seconds=settings.refresh_token_ttl_seconds),
        user_agent=user_agent,
        ip_address=ip_address,
    )
    session.add(token)
    session.flush()
    response = TokenResponse(
        access_token=create_access_token(settings, user.id),
        refresh_token=raw_refresh,
        expires_in=settings.access_token_ttl_seconds,
    )
    return response, token


def register_user(session: Session, payload: RegisterRequest, correlation_id: str | None) -> User:
    email = normalize_email(payload.email)
    existing = session.scalar(select(User).where(User.email == email))
    if existing is not None:
        raise AppError("conflict", "An account with this email already exists.", 409)
    user = User(
        email=email,
        password_hash=hash_password(payload.password),
        display_name=payload.display_name.strip(),
    )
    session.add(user)
    session.flush()
    write_audit(
        session,
        action="auth.register",
        resource_type="user",
        resource_id=str(user.id),
        outcome="success",
        actor_user_id=user.id,
        correlation_id=correlation_id,
        metadata={"email": email},
    )
    return user


def login_user(
    session: Session,
    settings: Settings,
    payload: LoginRequest,
    *,
    correlation_id: str | None,
    user_agent: str | None,
    ip_address: str | None,
) -> TokenResponse:
    email = normalize_email(payload.email)
    user = session.scalar(select(User).where(User.email == email))
    if user is None or user.status != "active" or not verify_password(payload.password, user.password_hash):
        write_audit(
            session,
            action="auth.login",
            resource_type="user",
            outcome="failure",
            correlation_id=correlation_id,
            metadata={"email": email},
        )
        raise AppError("unauthenticated", GENERIC_AUTH_ERROR, 401)
    tokens, _ = issue_tokens(
        session,
        settings,
        user,
        user_agent=user_agent,
        ip_address=ip_address,
    )
    write_audit(
        session,
        action="auth.login",
        resource_type="user",
        resource_id=str(user.id),
        outcome="success",
        actor_user_id=user.id,
        correlation_id=correlation_id,
    )
    return tokens


def _revoke_family(session: Session, family_id: UUID) -> None:
    session.execute(
        update(RefreshToken)
        .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=utcnow())
    )


def refresh_tokens(
    session: Session,
    settings: Settings,
    raw_refresh: str,
    *,
    correlation_id: str | None,
    user_agent: str | None,
    ip_address: str | None,
) -> TokenResponse:
    token_hash = sha256_hex(raw_refresh)
    stored = session.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
    if stored is None:
        raise AppError("unauthenticated", "Invalid refresh token.", 401)
    if stored.revoked_at is not None:
        _revoke_family(session, stored.family_id)
        write_audit(
            session,
            action="auth.refresh_reuse",
            resource_type="refresh_token",
            resource_id=str(stored.id),
            outcome="failure",
            actor_user_id=stored.user_id,
            correlation_id=correlation_id,
        )
        raise AppError("unauthenticated", "Invalid refresh token.", 401)
    if stored.expires_at <= utcnow():
        stored.revoked_at = utcnow()
        raise AppError("unauthenticated", "Invalid refresh token.", 401)
    user = session.get(User, stored.user_id)
    if user is None or user.status != "active":
        raise AppError("unauthenticated", "Invalid refresh token.", 401)
    stored.revoked_at = utcnow()
    tokens, replacement = issue_tokens(
        session,
        settings,
        user,
        family_id=stored.family_id,
        user_agent=user_agent,
        ip_address=ip_address,
    )
    stored.replaced_by_id = replacement.id
    write_audit(
        session,
        action="auth.refresh",
        resource_type="refresh_token",
        resource_id=str(replacement.id),
        outcome="success",
        actor_user_id=user.id,
        correlation_id=correlation_id,
    )
    return tokens


def logout_user(session: Session, raw_refresh: str, correlation_id: str | None) -> None:
    stored = session.scalar(select(RefreshToken).where(RefreshToken.token_hash == sha256_hex(raw_refresh)))
    if stored is None:
        return
    if stored.revoked_at is None:
        stored.revoked_at = utcnow()
    write_audit(
        session,
        action="auth.logout",
        resource_type="refresh_token",
        resource_id=str(stored.id),
        outcome="success",
        actor_user_id=stored.user_id,
        correlation_id=correlation_id,
    )
