from __future__ import annotations

from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from relayforge.audit import write_audit
from relayforge.connectors.credentials import encrypt_payload, public_credential
from relayforge.connectors.csv_connector import preview_csv, store_upload
from relayforge.connectors.errors import ConnectorError
from relayforge.connectors.mapping import validate_mapping
from relayforge.connectors.registry import definition_payload, get_connector, list_definitions
from relayforge.connectors.runtime import build_context, invoke, load_integration, public_integration
from relayforge.errors import AppError
from relayforge.models import (
    CredentialReference,
    FieldMapping,
    Integration,
    NormalizedRecord,
    SyncCheckpoint,
    SyncJob,
)
from relayforge.security import utcnow


def catalog() -> list[dict[str, object]]:
    return [definition_payload(item) for item in list_definitions()]


def list_integrations(session: Session, organization_id: UUID) -> list[dict[str, Any]]:
    rows = session.scalars(
        select(Integration)
        .where(Integration.organization_id == organization_id)
        .order_by(Integration.created_at.desc())
    ).all()
    return [public_integration(row) for row in rows]


def create_credential(
    session: Session,
    organization_id: UUID,
    *,
    name: str,
    auth_type: str,
    payload: dict[str, str] | None,
    backend: str,
    env_mapping: dict[str, str] | None,
    actor_user_id: UUID | None,
) -> dict[str, Any]:
    if backend not in {"encrypted", "environment"}:
        raise AppError("validation_error", "Unsupported credential backend.", 400)
    row = CredentialReference(
        id=uuid4(),
        organization_id=organization_id,
        name=name,
        backend=backend,
        auth_type=auth_type,
        encrypted_payload=encrypt_payload(payload or {}) if backend == "encrypted" else None,
        env_mapping=env_mapping or {},
        status="active",
    )
    session.add(row)
    session.flush()
    write_audit(
        session,
        action="credentials.create",
        resource_type="credential",
        outcome="succeeded",
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        resource_id=str(row.id),
        metadata={"name": name, "backend": backend, "auth_type": auth_type},
    )
    return public_credential(row)


def update_credential(
    session: Session,
    organization_id: UUID,
    credential_id: UUID,
    payload: dict[str, str],
    actor_user_id: UUID | None,
) -> dict[str, Any]:
    row = session.get(CredentialReference, credential_id)
    if row is None or row.organization_id != organization_id:
        raise AppError("not_found", "Credential not found.", 404)
    if row.status != "active":
        raise AppError("conflict", "Revoked credentials cannot be updated.", 409)
    row.encrypted_payload = encrypt_payload(payload)
    row.updated_at = utcnow()
    write_audit(
        session,
        action="credentials.update",
        resource_type="credential",
        outcome="succeeded",
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        resource_id=str(row.id),
        metadata={"name": row.name},
    )
    return public_credential(row)


def revoke_credential(
    session: Session, organization_id: UUID, credential_id: UUID, actor_user_id: UUID | None
) -> dict[str, Any]:
    row = session.get(CredentialReference, credential_id)
    if row is None or row.organization_id != organization_id:
        raise AppError("not_found", "Credential not found.", 404)
    row.status = "revoked"
    row.encrypted_payload = None
    row.updated_at = utcnow()
    write_audit(
        session,
        action="credentials.revoke",
        resource_type="credential",
        outcome="succeeded",
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        resource_id=str(row.id),
    )
    return public_credential(row)


def list_credentials(session: Session, organization_id: UUID) -> list[dict[str, Any]]:
    rows = session.scalars(
        select(CredentialReference)
        .where(CredentialReference.organization_id == organization_id)
        .order_by(CredentialReference.created_at.desc())
    ).all()
    return [public_credential(row) for row in rows]


def create_integration(
    session: Session,
    organization_id: UUID,
    *,
    name: str,
    connector_type: str,
    config: dict[str, Any],
    credential_id: UUID | None,
    actor_user_id: UUID | None,
) -> dict[str, Any]:
    connector = get_connector(connector_type)
    try:
        validated = connector.validate_config(config)
    except ConnectorError as exc:
        raise AppError(exc.category, exc.message, 400) from exc
    if credential_id is not None:
        credential = session.get(CredentialReference, credential_id)
        if credential is None or credential.organization_id != organization_id:
            raise AppError("not_found", "Credential not found.", 404)
    row = Integration(
        id=uuid4(),
        organization_id=organization_id,
        connector_type=connector_type,
        name=name,
        config=validated,
        credential_id=credential_id,
        status="configured",
        simulated=connector.definition.simulated,
        enabled=False,
        verified_live=False,
    )
    session.add(row)
    session.flush()
    write_audit(
        session,
        action="integrations.create",
        resource_type="integration",
        outcome="succeeded",
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        resource_id=str(row.id),
        metadata={"connector_type": connector_type, "name": name},
    )
    return public_integration(row)


def test_integration(session: Session, organization_id: UUID, integration_id: UUID) -> dict[str, Any]:
    integration = load_integration(session, organization_id, integration_id)
    connector = get_connector(integration.connector_type)
    context = build_context(session, integration)
    result = invoke(session, integration, "test_connection", lambda: connector.test_connection(context))
    integration.last_test_at = utcnow()
    integration.last_test_status = result.status
    integration.verified_live = bool(result.verified_live and result.ok)
    integration.last_error = None if result.ok else "Connection test failed."
    if result.ok:
        integration.status = "simulated" if integration.simulated or result.status == "simulated" else "connected"
    else:
        integration.status = "degraded"
    return {
        "integration": public_integration(integration),
        "result": result.detail,
        "verified_live": integration.verified_live,
    }


def discover_integration(session: Session, organization_id: UUID, integration_id: UUID) -> dict[str, Any]:
    integration = load_integration(session, organization_id, integration_id)
    connector = get_connector(integration.connector_type)
    context = build_context(session, integration)
    resources = invoke(session, integration, "discover_resources", lambda: connector.discover_resources(context))
    return {"items": resources}


def set_enabled(
    session: Session, organization_id: UUID, integration_id: UUID, enabled: bool, actor_user_id: UUID | None
) -> dict[str, Any]:
    integration = load_integration(session, organization_id, integration_id)
    if enabled and integration.last_test_status not in {"connected", "simulated"}:
        raise AppError("conflict", "Test the integration successfully before enabling it.", 409)
    integration.enabled = enabled
    integration.status = "disabled" if not enabled else integration.status
    integration.updated_at = utcnow()
    write_audit(
        session,
        action="integrations.enable" if enabled else "integrations.disable",
        resource_type="integration",
        outcome="succeeded",
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        resource_id=str(integration.id),
    )
    return public_integration(integration)


def save_mapping(
    session: Session,
    organization_id: UUID,
    integration_id: UUID,
    domain: str,
    mapping: dict[str, Any],
) -> dict[str, Any]:
    load_integration(session, organization_id, integration_id)
    try:
        validated = validate_mapping(mapping)
    except ConnectorError as exc:
        raise AppError(exc.category, exc.message, 400) from exc
    row = session.scalar(
        select(FieldMapping).where(
            FieldMapping.organization_id == organization_id,
            FieldMapping.integration_id == integration_id,
            FieldMapping.domain == domain,
        )
    )
    if row is None:
        row = FieldMapping(
            id=uuid4(),
            organization_id=organization_id,
            integration_id=integration_id,
            domain=domain,
            mapping=validated,
        )
        session.add(row)
    else:
        row.mapping = validated
        row.updated_at = utcnow()
    session.flush()
    return {"id": str(row.id), "domain": domain, "mapping": validated}


def upload_csv(session: Session, organization_id: UUID, integration_id: UUID, payload: bytes) -> dict[str, Any]:
    integration = load_integration(session, organization_id, integration_id)
    if integration.connector_type != "csv":
        raise AppError("validation_error", "CSV upload is only valid for CSV integrations.", 400)
    try:
        store_upload(organization_id, integration_id, payload)
        context = build_context(session, integration)
        mapping_row = session.scalar(
            select(FieldMapping).where(
                FieldMapping.integration_id == integration_id, FieldMapping.organization_id == organization_id
            )
        )
        preview = preview_csv(context, dict(mapping_row.mapping) if mapping_row else None)
    except ConnectorError as exc:
        raise AppError(exc.category, exc.message, 400) from exc
    return preview


def preview_integration(session: Session, organization_id: UUID, integration_id: UUID) -> dict[str, Any]:
    integration = load_integration(session, organization_id, integration_id)
    context = build_context(session, integration)
    if integration.connector_type == "csv":
        mapping_row = session.scalar(
            select(FieldMapping).where(
                FieldMapping.integration_id == integration_id, FieldMapping.organization_id == organization_id
            )
        )
        try:
            return preview_csv(context, dict(mapping_row.mapping) if mapping_row else None)
        except ConnectorError as exc:
            raise AppError(exc.category, exc.message, 400) from exc
    connector = get_connector(integration.connector_type)
    resource = str(integration.config.get("read_path") or _default_resource(integration.connector_type))
    result = invoke(
        session,
        integration,
        "read",
        lambda: connector.read(context, resource, query={"limit": 20}),
    )
    return {"preview": result.records, "row_count": result.raw_count}


def start_sync(
    session: Session,
    organization_id: UUID,
    integration_id: UUID,
    *,
    mode: str,
    resource: str,
    correlation_id: str,
) -> dict[str, Any]:
    integration = load_integration(session, organization_id, integration_id)
    if not integration.enabled:
        raise AppError("conflict", "Enable the integration before synchronizing.", 409)
    if mode not in {"full", "incremental"}:
        raise AppError("validation_error", "Sync mode must be full or incremental.", 400)
    job = SyncJob(
        id=uuid4(),
        organization_id=organization_id,
        integration_id=integration_id,
        mode=mode,
        resource=resource,
        status="pending",
        correlation_id=correlation_id,
    )
    session.add(job)
    session.flush()
    return public_sync_job(job)


def list_sync_jobs(session: Session, organization_id: UUID) -> list[dict[str, Any]]:
    rows = session.scalars(
        select(SyncJob).where(SyncJob.organization_id == organization_id).order_by(SyncJob.created_at.desc()).limit(50)
    ).all()
    return [public_sync_job(row) for row in rows]


def get_checkpoint(session: Session, organization_id: UUID, integration_id: UUID, resource: str) -> dict[str, Any]:
    row = session.scalar(
        select(SyncCheckpoint).where(
            SyncCheckpoint.organization_id == organization_id,
            SyncCheckpoint.integration_id == integration_id,
            SyncCheckpoint.resource == resource,
        )
    )
    return {"resource": resource, "cursor": row.cursor if row else None}


def cancel_sync(session: Session, organization_id: UUID, job_id: UUID) -> dict[str, Any]:
    job = session.get(SyncJob, job_id)
    if job is None or job.organization_id != organization_id:
        raise AppError("not_found", "Synchronization job not found.", 404)
    if job.status in {"succeeded", "failed", "cancelled"}:
        raise AppError("conflict", "This synchronization job can no longer be cancelled.", 409)
    job.status = "cancelled"
    job.completed_at = utcnow()
    return public_sync_job(job)


def list_mappings(session: Session, organization_id: UUID, integration_id: UUID) -> list[dict[str, Any]]:
    load_integration(session, organization_id, integration_id)
    rows = session.scalars(
        select(FieldMapping).where(
            FieldMapping.organization_id == organization_id,
            FieldMapping.integration_id == integration_id,
        )
    ).all()
    return [{"id": str(row.id), "domain": row.domain, "mapping": row.mapping} for row in rows]


def list_normalized_records(session: Session, organization_id: UUID, integration_id: UUID) -> dict[str, Any]:
    load_integration(session, organization_id, integration_id)
    rows = session.scalars(
        select(NormalizedRecord)
        .where(
            NormalizedRecord.organization_id == organization_id,
            NormalizedRecord.integration_id == integration_id,
        )
        .order_by(NormalizedRecord.updated_at.desc())
        .limit(50)
    ).all()
    from sqlalchemy import func

    total = int(
        session.scalar(
            select(func.count())
            .select_from(NormalizedRecord)
            .where(
                NormalizedRecord.organization_id == organization_id,
                NormalizedRecord.integration_id == integration_id,
            )
        )
        or 0
    )
    return {
        "count": total,
        "items": [
            {
                "id": str(row.id),
                "domain": row.domain,
                "source_id": row.source_id,
                "payload": row.payload,
                "provenance": row.provenance,
            }
            for row in rows
        ],
    }


def integration_health(session: Session, organization_id: UUID, integration_id: UUID) -> dict[str, Any]:
    integration = load_integration(session, organization_id, integration_id)
    connector = get_connector(integration.connector_type)
    jobs = session.scalars(
        select(SyncJob)
        .where(SyncJob.organization_id == organization_id, SyncJob.integration_id == integration_id)
        .order_by(SyncJob.created_at.desc())
        .limit(10)
    ).all()
    failed = [job for job in jobs if job.status == "failed"]
    return {
        "integration": public_integration(integration),
        "capabilities": list(connector.definition.capabilities),
        "last_successful_connection_test": integration.last_test_at.isoformat()
        if integration.last_test_at and integration.last_test_status in {"connected", "simulated"}
        else None,
        "last_successful_synchronization": integration.last_sync_at.isoformat() if integration.last_sync_at else None,
        "synchronization_failures": len(failed),
        "authentication_status": integration.status,
        "rate_limited": integration.status == "rate_limited",
        "recent_jobs": [public_sync_job(job) for job in jobs],
    }


def public_sync_job(job: SyncJob) -> dict[str, Any]:
    return {
        "id": str(job.id),
        "integration_id": str(job.integration_id),
        "mode": job.mode,
        "resource": job.resource,
        "status": job.status,
        "records_read": job.records_read,
        "records_written": job.records_written,
        "records_failed": job.records_failed,
        "error_detail": job.error_detail,
        "correlation_id": job.correlation_id,
        "started_at": job.started_at.isoformat() if job.started_at else None,
        "completed_at": job.completed_at.isoformat() if job.completed_at else None,
    }


def _default_resource(connector_type: str) -> str:
    return {
        "northstar_support": "tickets",
        "github": "issues",
        "slack": "channels",
        "postgresql": "list_records",
        "csv": "rows",
        "rest": "/",
    }.get(connector_type, "/")
