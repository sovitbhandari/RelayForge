from typing import Any


class ConnectorError(Exception):
    def __init__(
        self,
        category: str,
        message: str,
        *,
        retryable: bool = False,
        retry_after_seconds: float | None = None,
        status_code: int | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.category = category
        self.message = message
        self.retryable = retryable
        self.retry_after_seconds = retry_after_seconds
        self.status_code = status_code
        self.details = details or {}


AUTHENTICATION = "authentication_failure"
AUTHORIZATION = "authorization_failure"
VALIDATION = "validation_failure"
RATE_LIMIT = "rate_limit"
TEMPORARY = "temporary_network_failure"
PERMANENT = "permanent_external_failure"
UNCERTAIN = "uncertain_external_action_outcome"
UNSUPPORTED = "unsupported_operation"
SSRF = "ssrf_blocked"
