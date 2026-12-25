from __future__ import annotations

from typing import Any
from urllib.parse import urljoin

from relayforge.connectors.base import BaseConnector
from relayforge.connectors.errors import AUTHENTICATION, AUTHORIZATION, RATE_LIMIT, VALIDATION, ConnectorError
from relayforge.connectors.http import request_json
from relayforge.connectors.ssrf import resolve_and_validate
from relayforge.connectors.types import (
    ActionResult,
    ConnectionTestResult,
    ConnectorContext,
    ConnectorDefinition,
    ReadResult,
)

SLACK_DEFINITION = ConnectorDefinition(
    connector_type="slack",
    display_name="Slack",
    description="Slack workspace validation, channel discovery, and approved notifications.",
    version="1.0.0",
    capabilities=(
        "authenticate",
        "test_connection",
        "discover_resources",
        "read",
        "execute_action",
        "health_check",
        "process_webhook",
    ),
    config_schema={
        "type": "object",
        "properties": {
            "api_base_url": {"type": "string"},
            "allowed_channel_ids": {"type": "array", "items": {"type": "string"}},
        },
    },
    auth_requirements={
        "types": ["bearer"],
        "fields": ["token"],
        "scopes": ["channels:read", "channels:history", "chat:write", "users:read"],
    },
    operations=("test_connection", "discover_resources", "read", "post_message", "health_check"),
    action_risk={"chat.post_message": "sensitive"},
)


class SlackConnector(BaseConnector):
    definition = SLACK_DEFINITION

    def validate_config(self, config: dict[str, Any]) -> dict[str, Any]:
        base = str(config.get("api_base_url") or "https://slack.com/api").rstrip("/")
        resolve_and_validate(base)
        allowed = config.get("allowed_channel_ids") or []
        if not isinstance(allowed, list):
            raise ConnectorError(VALIDATION, "allowed_channel_ids must be a list.")
        return {**config, "api_base_url": base, "allowed_channel_ids": [str(item) for item in allowed]}

    def _headers(self, context: ConnectorContext) -> dict[str, str]:
        token = context.credentials.get("token")
        if not token:
            raise ConnectorError(AUTHENTICATION, "Slack integrations require a bot token.")
        return {"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=utf-8"}

    def _call(
        self,
        context: ConnectorContext,
        method: str,
        payload: dict[str, Any] | None = None,
        *,
        retry_writes: bool = True,
    ) -> dict[str, Any]:
        url = urljoin(context.config["api_base_url"] + "/", method)
        _, body, headers = request_json(
            "POST",
            url,
            headers=self._headers(context),
            json_body=payload or {},
            retry_writes=retry_writes,
        )
        if not isinstance(body, dict):
            raise ConnectorError(VALIDATION, "Slack returned an unexpected payload.")
        if body.get("ok") is True:
            return body
        error = str(body.get("error") or "unknown_error")
        if error in {"invalid_auth", "not_authed", "token_revoked"}:
            raise ConnectorError(AUTHENTICATION, "Slack authentication failed.")
        if error in {"ratelimited", "rate_limited"}:
            retry_after = headers.get("retry-after")
            delay = float(retry_after) if retry_after and retry_after.isdigit() else None
            raise ConnectorError(
                RATE_LIMIT, "Slack rate-limited the request.", retryable=True, retry_after_seconds=delay
            )
        if error in {"missing_scope", "not_in_channel", "channel_not_found"}:
            raise ConnectorError(AUTHORIZATION, "Slack denied access to the requested resource.")
        raise ConnectorError(VALIDATION, f"Slack request failed: {error}.")

    def test_connection(self, context: ConnectorContext) -> ConnectionTestResult:
        body = self._call(context, "auth.test")
        live = context.config["api_base_url"].startswith("https://slack.com/api")
        return ConnectionTestResult(
            ok=True,
            status="connected" if live else "simulated",
            detail={"team": body.get("team"), "team_id": body.get("team_id"), "user": body.get("user")},
            verified_live=live,
        )

    def discover_resources(self, context: ConnectorContext) -> list[dict[str, Any]]:
        body = self._call(context, "conversations.list", {"limit": 100, "exclude_archived": True})
        channels = body.get("channels") or []
        allowed = set(context.config.get("allowed_channel_ids") or [])
        resources = []
        for channel in channels:
            if not isinstance(channel, dict):
                continue
            channel_id = str(channel.get("id") or "")
            if allowed and channel_id not in allowed:
                continue
            resources.append({"id": channel_id, "name": channel.get("name"), "kind": "channel"})
        return resources

    def read(
        self,
        context: ConnectorContext,
        resource: str,
        *,
        cursor: str | None = None,
        query: dict[str, Any] | None = None,
    ) -> ReadResult:
        if resource == "channels":
            records = self.discover_resources(context)
            return ReadResult(records=records, raw_count=len(records))
        if resource != "messages":
            raise ConnectorError(VALIDATION, "Unknown Slack resource.")
        channel = str((query or {}).get("channel") or "")
        allowed = set(context.config.get("allowed_channel_ids") or [])
        if not channel:
            raise ConnectorError(VALIDATION, "Slack message reads require a channel.")
        if allowed and channel not in allowed:
            raise ConnectorError(AUTHORIZATION, "This Slack channel is not authorized for the integration.")
        payload: dict[str, Any] = {"channel": channel, "limit": 50}
        if cursor:
            payload["cursor"] = cursor
        body = self._call(context, "conversations.history", payload)
        messages = [item for item in body.get("messages", []) if isinstance(item, dict)]
        raw_metadata = body.get("response_metadata")
        metadata: dict[str, Any] = raw_metadata if isinstance(raw_metadata, dict) else {}
        next_cursor = metadata.get("next_cursor")
        return ReadResult(
            records=messages,
            next_cursor=str(next_cursor) if next_cursor else None,
            raw_count=len(messages),
        )

    def execute_action(
        self,
        context: ConnectorContext,
        action: str,
        params: dict[str, Any],
        *,
        idempotency_key: str,
    ) -> ActionResult:
        if action != "chat.post_message":
            raise ConnectorError(VALIDATION, "Unsupported Slack action.")
        channel = str(params.get("channel") or "")
        text = str(params.get("text") or "")
        allowed = set(context.config.get("allowed_channel_ids") or [])
        if not channel or not text:
            raise ConnectorError(VALIDATION, "Slack notifications require channel and text.")
        if allowed and channel not in allowed:
            raise ConnectorError(AUTHORIZATION, "This Slack channel is not authorized for the integration.")
        try:
            body = self._call(
                context,
                "chat.postMessage",
                {
                    "channel": channel,
                    "text": text,
                    "metadata": {
                        "event_type": "relayforge_action",
                        "event_payload": {"idempotency_key": idempotency_key},
                    },
                },
                retry_writes=False,
            )
        except ConnectorError as exc:
            if exc.category in {"temporary_network_failure", "uncertain_external_action_outcome"}:
                from relayforge.connectors.errors import UNCERTAIN

                raise ConnectorError(
                    UNCERTAIN,
                    "Slack notification outcome is uncertain and must be reconciled before retry.",
                    retryable=False,
                ) from exc
            raise
        return ActionResult(status="succeeded", external_id=str(body.get("ts") or ""), response=body)

    def process_webhook(
        self, context: ConnectorContext, payload: dict[str, Any], headers: dict[str, str]
    ) -> dict[str, Any]:
        event = payload.get("event") if isinstance(payload.get("event"), dict) else payload
        channel = str((event or {}).get("channel") or "")
        allowed = set(context.config.get("allowed_channel_ids") or [])
        if allowed and channel and channel not in allowed:
            raise ConnectorError(AUTHORIZATION, "This Slack channel is not authorized for the integration.")
        return {"accepted": True, "channel": channel, "simulated": not context.config["api_base_url"].startswith("https://slack.com")}
