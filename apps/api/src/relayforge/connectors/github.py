from __future__ import annotations

from typing import Any
from urllib.parse import urljoin

from relayforge.connectors.base import BaseConnector
from relayforge.connectors.errors import AUTHENTICATION, VALIDATION, ConnectorError
from relayforge.connectors.http import request_json
from relayforge.connectors.ssrf import resolve_and_validate
from relayforge.connectors.types import ConnectionTestResult, ConnectorContext, ConnectorDefinition, ReadResult

GITHUB_DEFINITION = ConnectorDefinition(
    connector_type="github",
    display_name="GitHub",
    description="Read-only GitHub repository, issue, and pull request access.",
    version="1.0.0",
    capabilities=("authenticate", "test_connection", "discover_resources", "read", "incremental_sync", "health_check"),
    config_schema={
        "type": "object",
        "properties": {
            "api_base_url": {"type": "string"},
            "owner": {"type": "string"},
            "repo": {"type": "string"},
        },
    },
    auth_requirements={
        "types": ["bearer"],
        "fields": ["token"],
        "scopes": ["contents:read", "issues:read", "metadata:read"],
    },
    operations=("test_connection", "discover_resources", "read", "health_check"),
    action_risk={},
)


class GitHubConnector(BaseConnector):
    definition = GITHUB_DEFINITION

    def validate_config(self, config: dict[str, Any]) -> dict[str, Any]:
        base = str(config.get("api_base_url") or "https://api.github.com").rstrip("/")
        resolve_and_validate(base)
        return {
            **config,
            "api_base_url": base,
            "owner": str(config.get("owner") or ""),
            "repo": str(config.get("repo") or ""),
        }

    def _headers(self, context: ConnectorContext) -> dict[str, str]:
        token = context.credentials.get("token")
        if not token:
            raise ConnectorError(AUTHENTICATION, "GitHub integrations require a token credential.")
        return {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    def test_connection(self, context: ConnectorContext) -> ConnectionTestResult:
        status, payload, headers = request_json(
            "GET",
            urljoin(context.config["api_base_url"] + "/", "user"),
            headers=self._headers(context),
        )
        if not isinstance(payload, dict) or "login" not in payload:
            raise ConnectorError(VALIDATION, "GitHub connection test returned an unexpected payload.")
        live = context.config["api_base_url"].startswith("https://api.github.com")
        return ConnectionTestResult(
            ok=status == 200,
            status="connected" if live else "simulated",
            detail={
                "login": payload.get("login"),
                "rate_remaining": headers.get("x-ratelimit-remaining"),
            },
            verified_live=live,
        )

    def discover_resources(self, context: ConnectorContext) -> list[dict[str, Any]]:
        _, payload, _ = request_json(
            "GET",
            urljoin(context.config["api_base_url"] + "/", "user/repos"),
            headers=self._headers(context),
            params={"per_page": 50},
        )
        repos = payload if isinstance(payload, list) else []
        return [
            {"name": item.get("full_name"), "kind": "repository", "private": item.get("private")}
            for item in repos
            if isinstance(item, dict)
        ]

    def read(
        self,
        context: ConnectorContext,
        resource: str,
        *,
        cursor: str | None = None,
        query: dict[str, Any] | None = None,
    ) -> ReadResult:
        owner = context.config.get("owner")
        repo = context.config.get("repo")
        params: dict[str, Any] = {"per_page": 30, "page": int(cursor or 1)}
        if query:
            params.update({key: value for key, value in query.items() if value is not None})
        if resource == "issues":
            if not owner or not repo:
                raise ConnectorError(VALIDATION, "Issue retrieval requires owner and repo.")
            path = f"repos/{owner}/{repo}/issues"
        elif resource == "issue_search":
            path = "search/issues"
            params["q"] = (query or {}).get("q") or f"repo:{owner}/{repo}"
        elif resource == "pulls":
            if not owner or not repo:
                raise ConnectorError(VALIDATION, "Pull request retrieval requires owner and repo.")
            path = f"repos/{owner}/{repo}/pulls"
        else:
            raise ConnectorError(VALIDATION, "Unknown GitHub resource.")
        _, payload, headers = request_json(
            "GET",
            urljoin(context.config["api_base_url"] + "/", path),
            headers=self._headers(context),
            params=params,
        )
        if headers.get("x-ratelimit-remaining") == "0" and not payload:
            from relayforge.connectors.errors import RATE_LIMIT

            raise ConnectorError(RATE_LIMIT, "GitHub rate limit is exhausted.", retryable=True)
        if isinstance(payload, dict):
            records = [item for item in payload.get("items", []) if isinstance(item, dict)]
        else:
            records = [item for item in payload if isinstance(item, dict)]
        next_cursor = str(int(params["page"]) + 1) if len(records) == int(params["per_page"]) else None
        return ReadResult(records=records, next_cursor=next_cursor, raw_count=len(records))
