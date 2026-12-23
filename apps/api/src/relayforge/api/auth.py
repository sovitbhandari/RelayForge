from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from relayforge.config import Settings, get_settings
from relayforge.cookies import (
    REFRESH_COOKIE,
    clear_auth_cookies,
    cookie_auth_requested,
    new_csrf_token,
    require_csrf,
    set_auth_cookies,
)
from relayforge.db import apply_rls_context, get_db
from relayforge.deps import get_current_user
from relayforge.errors import AppError
from relayforge.models import User
from relayforge.rate_limit import enforce_login_rate_limit
from relayforge.schemas import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from relayforge.services import auth as auth_service

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


def _client_meta(request: Request) -> tuple[str | None, str | None]:
    user_agent = request.headers.get("user-agent")
    ip_address = request.client.host if request.client else None
    return user_agent, ip_address


def _issue_response(
    request: Request,
    response: Response,
    settings: Settings,
    tokens: TokenResponse,
) -> TokenResponse:
    if tokens.refresh_token is None:
        raise AppError("internal_error", "Refresh token was not issued.", 500)
    csrf_token = new_csrf_token()
    set_auth_cookies(response, settings, tokens.refresh_token, csrf_token)
    if cookie_auth_requested(request):
        return TokenResponse(
            access_token=tokens.access_token,
            refresh_token=None,
            expires_in=tokens.expires_in,
        )
    return tokens


@router.post("/register", response_model=UserResponse, status_code=201)
def register(
    payload: RegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> UserResponse:
    user = auth_service.register_user(db, payload, getattr(request.state, "request_id", None))
    apply_rls_context(db, user_id=user.id)
    return UserResponse.model_validate(user)


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> TokenResponse:
    user_agent, ip_address = _client_meta(request)
    identifier = f"{payload.email.lower()}:{ip_address or 'unknown'}"
    enforce_login_rate_limit(settings, identifier)
    tokens = auth_service.login_user(
        db,
        settings,
        payload,
        correlation_id=getattr(request.state, "request_id", None),
        user_agent=user_agent,
        ip_address=ip_address,
    )
    return _issue_response(request, response, settings, tokens)


@router.post("/refresh", response_model=TokenResponse)
def refresh(
    payload: RefreshRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> TokenResponse:
    user_agent, ip_address = _client_meta(request)
    raw_refresh = payload.refresh_token
    if raw_refresh is None:
        raw_refresh = request.cookies.get(REFRESH_COOKIE)
        if raw_refresh:
            require_csrf(request)
    if not raw_refresh:
        raise AppError("unauthenticated", "Invalid refresh token.", 401)
    tokens = auth_service.refresh_tokens(
        db,
        settings,
        raw_refresh,
        correlation_id=getattr(request.state, "request_id", None),
        user_agent=user_agent,
        ip_address=ip_address,
    )
    return _issue_response(request, response, settings, tokens)


@router.post("/logout", status_code=204)
def logout(
    payload: RefreshRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> None:
    raw_refresh = payload.refresh_token
    if raw_refresh is None:
        raw_refresh = request.cookies.get(REFRESH_COOKIE)
        if raw_refresh:
            require_csrf(request)
    if raw_refresh:
        auth_service.logout_user(db, raw_refresh, getattr(request.state, "request_id", None))
    clear_auth_cookies(response, settings)


@router.get("/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(user)
