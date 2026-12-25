from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from relayforge.models import AuditRecord

SENSITIVE_KEYS = {
    "password",
    "token",
    "refresh_token",
    "access_token",
    "secret",
    "authorization",
    "api_key",
    "api_key_secret",
    "csrf_token",
    "client_secret",
    "private_key",
    "encrypted_payload",
}


def _is_sensitive(key: str) -> bool:
    lowered = key.lower()
    return lowered in SENSITIVE_KEYS or lowered.endswith("_token") or lowered.endswith("_secret")


def redact_metadata(metadata: dict[str, Any] | None) -> dict[str, Any]:
    if not metadata:
        return {}
    redacted: dict[str, Any] = {}
    for key, value in metadata.items():
        if _is_sensitive(key):
            redacted[key] = "[redacted]"
        elif isinstance(value, dict):
            redacted[key] = redact_metadata(value)
        elif isinstance(value, list):
            redacted[key] = [
                redact_metadata(item) if isinstance(item, dict) else item for item in value
            ]
        else:
            redacted[key] = value
    return redacted


def write_audit(
    session: Session,
    *,
    action: str,
    resource_type: str,
    outcome: str,
    organization_id: UUID | None = None,
    actor_user_id: UUID | None = None,
    actor_type: str = "user",
    resource_id: str | None = None,
    correlation_id: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> AuditRecord:
    record = AuditRecord(
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        actor_type=actor_type,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        outcome=outcome,
        correlation_id=correlation_id,
        metadata_json=redact_metadata(metadata),
    )
    session.add(record)
    session.flush()
    return record
