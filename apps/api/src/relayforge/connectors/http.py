from __future__ import annotations

import random
import time
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx

from relayforge.config import get_settings
from relayforge.connectors.errors import (
    AUTHENTICATION,
    AUTHORIZATION,
    PERMANENT,
    RATE_LIMIT,
    TEMPORARY,
    UNCERTAIN,
    VALIDATION,
    ConnectorError,
)
from relayforge.connectors.ssrf import resolve_destination, validate_redirect

MAX_REDIRECTS = 3
MAX_ATTEMPTS = 4
SENSITIVE_HEADERS = {"authorization", "cookie", "proxy-authorization", "x-api-key"}


def classify_status(status_code: int, retry_after: str | None = None) -> ConnectorError:
    delay = None
    if retry_after:
        try:
            delay = float(retry_after)
        except ValueError:
            delay = None
    if status_code == 401:
        return ConnectorError(AUTHENTICATION, "The external system rejected the credentials.", status_code=status_code)
    if status_code == 403:
        return ConnectorError(AUTHORIZATION, "The external system denied this operation.", status_code=status_code)
    if status_code == 429:
        return ConnectorError(
            RATE_LIMIT,
            "The external system rate-limited the request.",
            retryable=True,
            retry_after_seconds=delay,
            status_code=status_code,
        )
    if status_code >= 500:
        return ConnectorError(
            TEMPORARY,
            "The external system returned a temporary failure.",
            retryable=True,
            status_code=status_code,
        )
    if status_code >= 400:
        return ConnectorError(VALIDATION, "The external system rejected the request.", status_code=status_code)
    return ConnectorError(PERMANENT, "The external system returned an unexpected status.", status_code=status_code)


def _strip_credentials(headers: dict[str, str] | None, auth: tuple[str, str] | None) -> tuple[dict[str, str], None]:
    cleaned = {key: value for key, value in (headers or {}).items() if key.lower() not in SENSITIVE_HEADERS}
    return cleaned, None


def request_json(
    method: str,
    url: str,
    *,
    headers: dict[str, str] | None = None,
    params: dict[str, Any] | None = None,
    json_body: dict[str, Any] | None = None,
    timeout: float = 10.0,
    auth: tuple[str, str] | None = None,
    allow_redirects: bool = True,
    retry_writes: bool = False,
) -> tuple[int, dict[str, Any] | list[Any], httpx.Headers]:
    settings = get_settings()
    destination = resolve_destination(url, settings)
    current = destination.url
    origin_host = destination.hostname.lower()
    request_headers = dict(headers or {})
    request_auth = auth
    write = method.upper() not in {"GET", "HEAD"}
    max_attempts = 1 if write and not retry_writes else MAX_ATTEMPTS
    attempt = 0
    redirects = 0
    while True:
        attempt += 1
        pinned = resolve_destination(current, settings)
        outbound_headers = {**request_headers, "Host": pinned.host_header}
        try:
            with httpx.Client(timeout=timeout, follow_redirects=False) as client:
                request_kwargs: dict[str, Any] = {
                    "headers": outbound_headers,
                    "params": params,
                    "json": json_body,
                    "auth": request_auth,
                }
                if pinned.scheme == "https":
                    request_kwargs["extensions"] = {"sni_hostname": pinned.hostname}
                response = client.request(method, pinned.pinned_url, **request_kwargs)
        except httpx.TimeoutException as exc:
            if write:
                raise ConnectorError(
                    UNCERTAIN,
                    "The external write timed out and the outcome is uncertain.",
                    retryable=False,
                ) from exc
            error = ConnectorError(TEMPORARY, "The external request timed out.", retryable=True)
            if attempt >= max_attempts:
                raise error from exc
            _sleep(attempt, None)
            continue
        except httpx.HTTPError as exc:
            if write:
                raise ConnectorError(
                    UNCERTAIN,
                    "The external write failed after it may have been accepted.",
                    retryable=False,
                ) from exc
            error = ConnectorError(TEMPORARY, "The external request failed.", retryable=True)
            if attempt >= max_attempts:
                raise error from exc
            _sleep(attempt, None)
            continue

        if allow_redirects and response.status_code in {301, 302, 303, 307, 308}:
            location = response.headers.get("location")
            if not location:
                raise ConnectorError(PERMANENT, "The external system returned a redirect without a destination.")
            next_url = urljoin(current, location)
            validate_redirect(next_url, settings)
            next_host = (urlparse(next_url).hostname or "").lower()
            if next_host != origin_host:
                request_headers, request_auth = _strip_credentials(request_headers, request_auth)
            current = next_url
            redirects += 1
            if redirects > MAX_REDIRECTS:
                raise ConnectorError(PERMANENT, "The external system exceeded the redirect limit.")
            continue

        if response.status_code >= 400:
            error = classify_status(response.status_code, response.headers.get("retry-after"))
            if write and error.category == TEMPORARY:
                raise ConnectorError(
                    UNCERTAIN,
                    "The external write returned a temporary failure and the outcome is uncertain.",
                    retryable=False,
                    status_code=response.status_code,
                )
            if error.retryable and attempt < max_attempts and not write:
                _sleep(attempt, error.retry_after_seconds)
                continue
            raise error

        if not response.content:
            return response.status_code, {}, response.headers
        try:
            payload = response.json()
        except ValueError as exc:
            raise ConnectorError(VALIDATION, "The external system returned a non-JSON response.") from exc
        if not isinstance(payload, dict | list):
            raise ConnectorError(VALIDATION, "The external system returned an unexpected JSON payload.")
        return response.status_code, payload, response.headers


def _sleep(attempt: int, retry_after: float | None) -> None:
    if retry_after is not None:
        time.sleep(min(retry_after, 5.0))
        return
    delay = min(4.0, 0.2 * (2 ** (attempt - 1)))
    time.sleep(delay + random.uniform(0, 0.1))
