import secrets

from fastapi import Request, Response

from relayforge.config import Settings
from relayforge.errors import AppError

REFRESH_COOKIE = "rf_refresh"
CSRF_COOKIE = "rf_csrf"
CSRF_HEADER = "x-csrf-token"
COOKIE_AUTH_HEADER = "x-auth-mode"


def cookie_auth_requested(request: Request) -> bool:
    return request.headers.get(COOKIE_AUTH_HEADER, "").lower() == "cookie"


def new_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def set_auth_cookies(response: Response, settings: Settings, refresh_token: str, csrf_token: str) -> None:
    secure = settings.is_production
    response.set_cookie(
        REFRESH_COOKIE,
        refresh_token,
        httponly=True,
        secure=secure,
        samesite="lax",
        path="/api/v1/auth",
        max_age=settings.refresh_token_ttl_seconds,
    )
    response.set_cookie(
        CSRF_COOKIE,
        csrf_token,
        httponly=False,
        secure=secure,
        samesite="lax",
        path="/",
        max_age=settings.refresh_token_ttl_seconds,
    )


def clear_auth_cookies(response: Response, settings: Settings) -> None:
    secure = settings.is_production
    response.delete_cookie(REFRESH_COOKIE, path="/api/v1/auth", secure=secure, httponly=True, samesite="lax")
    response.delete_cookie(CSRF_COOKIE, path="/", secure=secure, httponly=False, samesite="lax")


def require_csrf(request: Request) -> None:
    cookie_token = request.cookies.get(CSRF_COOKIE)
    header_token = request.headers.get(CSRF_HEADER)
    if not cookie_token or not header_token or cookie_token != header_token:
        raise AppError("csrf_failed", "CSRF validation failed.", 403)
