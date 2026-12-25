from __future__ import annotations

from typing import Any
from urllib.parse import urljoin, urlparse

from relayforge.config import get_settings
from relayforge.connectors.base import BaseConnector
from relayforge.connectors.errors import VALIDATION, ConnectorError
from relayforge.connectors.http import request_json
from relayforge.connectors.ssrf import resolve_and_validate
from relayforge.connectors.types import ConnectionTestResult, ConnectorContext, ConnectorDefinition, ReadResult

REST_DEFINITION = ConnectorDefinition(
    connector_type="rest",
    display_name="Generic REST API",
    description="Configurable HTTP API connector with SSRF protections, pagination, and classified retries.",
    version="1.0.0",
    capabilities=("authenticate", "test_connection", "discover_resources", "read", "incremental_sync", "health_check"),
    config_schema={
        "type": "object",
        "required": ["base_url"],
        "properties": {
            "base_url": {"type": "string"},
            "allowed_methods": {"type": "array", "items": {"type": "string"}},
            "headers": {"type": "object"},
            "timeout_seconds": {"type": "number"},
            "health_path": {"type": "string"},
            "read_path": {"type": "string"},
            "records_field": {"type": "string"},
            "pagination": {"type": "object"},
            "auth_type": {"type": "string"},
            "api_key_header": {"type": "string"},
        },
    },
    auth_requirements={"types": ["none", "api_key", "bearer", "basic"]},
    operations=("test_connection", "discover_resources", "read", "health_check"),
    action_risk={},
)


class RestConnector(BaseConnector):
    definition = REST_DEFINITION

    def validate_config(self, config: dict[str, Any]) -> dict[str, Any]:
        base_url = str(config.get("base_url") or "").rstrip("/")
        if not base_url:
            raise ConnectorError(VALIDATION, "REST connectors require base_url.")
        resolve_and_validate(base_url)
        methods = [str(item).upper() for item in config.get("allowed_methods") or ["GET"]]
        if any(method not in {"GET", "POST", "PUT", "PATCH", "DELETE"} for method in methods):
            raise ConnectorError(VALIDATION, "REST connectors contain an unsupported HTTP method.")
        auth_type = str(config.get("auth_type") or "none")
        if auth_type not in {"none", "api_key", "bearer", "basic"}:
            raise ConnectorError(VALIDATION, "Unsupported REST authentication type.")
        return {
            **config,
            "base_url": base_url,
            "allowed_methods": methods,
            "timeout_seconds": float(config.get("timeout_seconds") or 10),
            "health_path": str(config.get("health_path") or "/health"),
            "read_path": str(config.get("read_path") or "/"),
            "records_field": str(config.get("records_field") or "items"),
            "auth_type": auth_type,
            "api_key_header": str(config.get("api_key_header") or "X-API-Key"),
            "pagination": config.get("pagination") or {"style": "page", "page_param": "page"},
        }

    def _headers_and_auth(self, context: ConnectorContext) -> tuple[dict[str, str], tuple[str, str] | None]:
        headers = {str(key): str(value) for key, value in (context.config.get("headers") or {}).items()}
        auth_type = context.config.get("auth_type") or "none"
        auth = None
        if auth_type == "api_key":
            headers[str(context.config.get("api_key_header") or "X-API-Key")] = context.credentials.get("api_key", "")
        elif auth_type == "bearer":
            headers["Authorization"] = f"Bearer {context.credentials.get('token', '')}"
        elif auth_type == "basic":
            auth = (context.credentials.get("username", ""), context.credentials.get("password", ""))
        return headers, auth

    def test_connection(self, context: ConnectorContext) -> ConnectionTestResult:
        headers, auth = self._headers_and_auth(context)
        url = urljoin(context.config["base_url"] + "/", context.config["health_path"].lstrip("/"))
        status, payload, _ = request_json(
            "GET",
            url,
            headers=headers,
            timeout=float(context.config["timeout_seconds"]),
            auth=auth,
        )
        detail = payload if isinstance(payload, dict) else {"items": payload}
        simulated = _is_simulated_destination(context.config["base_url"])
        return ConnectionTestResult(
            ok=status < 400,
            status="simulated" if simulated else "connected",
            detail=detail,
            verified_live=False,
        )

    def discover_resources(self, context: ConnectorContext) -> list[dict[str, Any]]:
        return [{"name": context.config.get("read_path") or "/", "kind": "http_collection"}]

    def read(
        self,
        context: ConnectorContext,
        resource: str,
        *,
        cursor: str | None = None,
        query: dict[str, Any] | None = None,
    ) -> ReadResult:
        if "GET" not in context.config.get("allowed_methods", ["GET"]):
            raise ConnectorError(VALIDATION, "GET is not an authorized method for this REST integration.")
        headers, auth = self._headers_and_auth(context)
        params = dict(query or {})
        pagination = context.config.get("pagination") or {}
        style = pagination.get("style")
        if cursor and style == "page":
            params[str(pagination.get("page_param") or "page")] = cursor
        elif cursor and style == "cursor":
            params[str(pagination.get("cursor_param") or "cursor")] = cursor
        path = resource or context.config["read_path"]
        if "://" in str(path) or str(path).startswith("//"):
            raise ConnectorError(VALIDATION, "REST resources must be relative paths on the configured base URL.")
        url = urljoin(context.config["base_url"] + "/", str(path).lstrip("/"))
        _, payload, headers_out = request_json(
            "GET",
            url,
            headers=headers,
            params=params,
            timeout=float(context.config["timeout_seconds"]),
            auth=auth,
        )
        records: list[dict[str, Any]]
        next_cursor = None
        if isinstance(payload, list):
            records = [item for item in payload if isinstance(item, dict)]
        else:
            raw = payload.get(context.config.get("records_field") or "items", [])
            records = [item for item in raw if isinstance(item, dict)] if isinstance(raw, list) else []
            next_cursor = payload.get("next_cursor") or payload.get("next_page")
            if isinstance(next_cursor, int):
                next_cursor = str(next_cursor)
        link = headers_out.get("link")
        if not next_cursor and link and 'rel="next"' in link:
            next_cursor = "next"
        return ReadResult(
            records=records,
            next_cursor=str(next_cursor) if next_cursor else None,
            raw_count=len(records),
        )


def _is_simulated_destination(base_url: str) -> bool:
    settings = get_settings()
    allowed = {item.strip().lower() for item in settings.connector_dev_allowlist.split(",") if item.strip()}
    parsed = urlparse(base_url)
    hostname = (parsed.hostname or "").lower()
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    return bool({hostname, f"{hostname}:{port}"} & allowed)
