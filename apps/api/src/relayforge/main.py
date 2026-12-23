import logging
import uuid
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from starlette.middleware.base import BaseHTTPMiddleware

from relayforge.api import (
    api_keys,
    approvals,
    audit,
    auth,
    documents,
    events,
    health,
    integrations,
    memberships,
    organizations,
    overview,
    roles,
    workflows,
)
from relayforge.config import get_settings
from relayforge.errors import AppError, app_error_handler, error_body, unhandled_error_handler

settings = get_settings()
logging.basicConfig(level=settings.relayforge_log_level)
logger = logging.getLogger("relayforge")


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-Id"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        return response


def create_app() -> FastAPI:
    application = FastAPI(
        title="RelayForge API",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )
    application.add_middleware(RequestContextMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "X-Organization-Id",
            "X-Request-Id",
            "X-CSRF-Token",
            "X-Auth-Mode",
        ],
    )
    application.add_exception_handler(AppError, app_error_handler)  # type: ignore[arg-type]
    application.add_exception_handler(Exception, unhandled_error_handler)

    @application.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        request_id = getattr(request.state, "request_id", "unknown")
        return JSONResponse(
            status_code=422,
            content=error_body(
                "validation_error",
                "Request validation failed.",
                request_id,
                {"errors": exc.errors()},
            ),
        )

    application.include_router(health.router)
    application.include_router(auth.router)
    application.include_router(organizations.router)
    application.include_router(memberships.router)
    application.include_router(roles.router)
    application.include_router(api_keys.router)
    application.include_router(audit.router)
    application.include_router(overview.router)
    application.include_router(events.router)
    application.include_router(workflows.router)
    application.include_router(approvals.router)
    application.include_router(documents.router)
    application.include_router(integrations.router)
    return application


app = create_app()
