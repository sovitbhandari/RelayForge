from __future__ import annotations

import json
import os
from typing import Any, Protocol
from uuid import UUID

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy.orm import Session

from relayforge.config import Settings, get_settings
from relayforge.errors import AppError
from relayforge.models import CredentialReference

SECRET_FIELD_NAMES = {
    "password",
    "token",
    "secret",
    "api_key",
    "access_token",
    "refresh_token",
    "client_secret",
    "private_key",
}


def _fernet(settings: Settings | None = None) -> Fernet:
    settings = settings or get_settings()
    try:
        return Fernet(settings.credential_encryption_key.encode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise AppError("credential_store_unavailable", "Credential encryption is not configured.", 500) from exc


def encrypt_payload(payload: dict[str, str], settings: Settings | None = None) -> str:
    return _fernet(settings).encrypt(json.dumps(payload).encode("utf-8")).decode("utf-8")


def decrypt_payload(token: str, settings: Settings | None = None) -> dict[str, str]:
    try:
        raw = _fernet(settings).decrypt(token.encode("utf-8"))
    except InvalidToken as exc:
        raise AppError("credential_unavailable", "Stored credentials could not be decrypted.", 500) from exc
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict):
        raise AppError("credential_unavailable", "Stored credentials are invalid.", 500)
    return {str(key): str(value) for key, value in data.items()}


class CredentialStore(Protocol):
    def put(self, payload: dict[str, str]) -> str: ...

    def get(self, reference: str) -> dict[str, str]: ...

    def delete(self, reference: str) -> None: ...


class EncryptedLocalStore:
    """Local encrypted credential backend. Cloud deployments can replace this with AWS Secrets Manager."""

    def put(self, payload: dict[str, str]) -> str:
        return encrypt_payload(payload)

    def get(self, reference: str) -> dict[str, str]:
        return decrypt_payload(reference)

    def delete(self, reference: str) -> None:
        return None


def resolve_credentials(session: Session, credential_id: UUID | None) -> dict[str, str]:
    if credential_id is None:
        return {}
    row = session.get(CredentialReference, credential_id)
    if row is None or row.status != "active":
        raise AppError("credential_unavailable", "Credential reference is missing or revoked.", 409)
    if row.backend == "environment":
        resolved: dict[str, str] = {}
        mapping = row.env_mapping or {}
        for field, env_name in mapping.items():
            value = os.environ.get(str(env_name))
            if not value:
                raise AppError(
                    "credential_unavailable",
                    "An environment-backed credential is not configured.",
                    409,
                )
            resolved[str(field)] = value
        return resolved
    if not row.encrypted_payload:
        raise AppError("credential_unavailable", "Credential payload is missing.", 409)
    return decrypt_payload(row.encrypted_payload)


def public_credential(row: CredentialReference) -> dict[str, Any]:
    return {
        "id": str(row.id),
        "name": row.name,
        "backend": row.backend,
        "auth_type": row.auth_type,
        "status": row.status,
        "last_health_status": row.last_health_status,
        "last_health_at": row.last_health_at.isoformat() if row.last_health_at else None,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
    }


def redact_secrets(value: Any) -> Any:
    if isinstance(value, dict):
        redacted: dict[str, Any] = {}
        for key, item in value.items():
            lowered = str(key).lower()
            if lowered in SECRET_FIELD_NAMES or lowered.endswith("_token") or lowered.endswith("_secret"):
                redacted[key] = "[redacted]"
            else:
                redacted[key] = redact_secrets(item)
        return redacted
    if isinstance(value, list):
        return [redact_secrets(item) for item in value]
    return value
