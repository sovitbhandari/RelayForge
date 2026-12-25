from __future__ import annotations

from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session
from temporalio import activity

from relayforge.connectors.errors import ConnectorError
from relayforge.connectors.mapping import apply_mapping
from relayforge.connectors.registry import get_connector
from relayforge.connectors.runtime import build_context, load_integration
from relayforge.db import SessionLocal, apply_rls_context
from relayforge.models import FieldMapping, NormalizedRecord, SyncCheckpoint, SyncJob
from relayforge.security import utcnow


def _as_dict(value: object) -> dict[str, object]:
    if isinstance(value, dict):
        return {str(key): item for key, item in value.items()}
    return {}


def _run(organization_id: str, fn):  # type: ignore[no-untyped-def]
    session = SessionLocal()
    try:
        session.begin()
        apply_rls_context(session, organization_id=UUID(organization_id))
        result = fn(session)
        session.commit()
        return result
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@activity.defn
def run_sync_job_activity(payload: dict[str, Any]) -> dict[str, Any]:
    def inner(session: Session) -> dict[str, Any]:
        job = session.get(SyncJob, UUID(payload["job_id"]))
        if job is None or job.organization_id != UUID(payload["organization_id"]):
            raise ConnectorError("validation_failure", "Sync job not found.")
        if job.status == "cancelled":
            return {"status": "cancelled"}
        if job.status == "succeeded":
            return {"status": "succeeded", "records_written": job.records_written, "records_failed": job.records_failed}
        integration = load_integration(session, job.organization_id, job.integration_id)
        if not integration.enabled:
            raise ConnectorError("validation_failure", "The integration is disabled.")
        job.status = "running"
        job.started_at = utcnow()
        mapping_row = session.scalar(
            select(FieldMapping).where(
                FieldMapping.organization_id == job.organization_id,
                FieldMapping.integration_id == job.integration_id,
            )
        )
        domain_for_resource = {
            "tickets": "support_ticket",
            "ticket": "support_ticket",
            "customer": "customer",
            "incidents": "incident",
            "list_records": "shipment",
            "rows": "csv",
        }.get(job.resource)
        if domain_for_resource:
            mapping_row = session.scalar(
                select(FieldMapping).where(
                    FieldMapping.organization_id == job.organization_id,
                    FieldMapping.integration_id == job.integration_id,
                    FieldMapping.domain == domain_for_resource,
                )
            ) or mapping_row
        checkpoint = session.scalar(
            select(SyncCheckpoint).where(
                SyncCheckpoint.organization_id == job.organization_id,
                SyncCheckpoint.integration_id == job.integration_id,
                SyncCheckpoint.resource == job.resource,
            )
        )
        cursor = None if job.mode == "full" or checkpoint is None else checkpoint.cursor
        connector = get_connector(integration.connector_type)
        context = build_context(session, integration, job.correlation_id)
        written = 0
        failed = 0
        read_count = 0
        last_successful_cursor = cursor
        try:
            while True:
                page = connector.read(context, job.resource, cursor=cursor)
                read_count += page.raw_count
                page_failed = 0
                for record in page.records:
                    if mapping_row is None:
                        source_id = str(record.get("id") or record.get("source_id") or "")
                        normalized = {
                            "source_system": integration.connector_type,
                            "source_id": source_id,
                            "normalized": record,
                            "errors": [] if source_id else [{"field": "id", "error": "Source identifier is missing."}],
                            "valid": bool(source_id),
                            "provenance": {"original": record, "source_system": integration.connector_type},
                        }
                    else:
                        mapping = dict(mapping_row.mapping)
                        normalized = apply_mapping(
                            record,
                            mapping,
                            source_system=integration.connector_type,
                            source_id_field=str(mapping.get("source_id_field") or "id"),
                        )
                    if not normalized["valid"] or not normalized["source_id"]:
                        failed += 1
                        page_failed += 1
                        continue
                    existing = session.scalar(
                        select(NormalizedRecord).where(
                            NormalizedRecord.organization_id == job.organization_id,
                            NormalizedRecord.integration_id == job.integration_id,
                            NormalizedRecord.source_id == normalized["source_id"],
                        )
                    )
                    if existing is None:
                        session.add(
                            NormalizedRecord(
                                id=uuid4(),
                                organization_id=job.organization_id,
                                integration_id=job.integration_id,
                                domain=str((mapping_row.mapping if mapping_row else {}).get("domain") or job.resource),
                                source_id=str(normalized["source_id"]),
                                payload=_as_dict(normalized["normalized"]),
                                provenance=_as_dict(normalized["provenance"]),
                            )
                        )
                    else:
                        existing.payload = _as_dict(normalized["normalized"])
                        existing.provenance = _as_dict(normalized["provenance"])
                        existing.updated_at = utcnow()
                    written += 1
                if page_failed:
                    job.records_read = read_count
                    job.records_written = written
                    job.records_failed = failed
                    job.status = "failed"
                    job.error_detail = (
                        "Synchronization stopped before advancing the checkpoint "
                        "because a page contained invalid records."
                    )
                    job.completed_at = utcnow()
                    return {"status": job.status, "records_written": written, "records_failed": failed}
                last_successful_cursor = page.next_cursor
                if checkpoint is None:
                    checkpoint = SyncCheckpoint(
                        id=uuid4(),
                        organization_id=job.organization_id,
                        integration_id=job.integration_id,
                        resource=job.resource,
                        cursor=page.next_cursor,
                    )
                    session.add(checkpoint)
                else:
                    checkpoint.cursor = page.next_cursor
                    checkpoint.updated_at = utcnow()
                session.flush()
                if not page.next_cursor:
                    break
                cursor = page.next_cursor
            job.records_read = read_count
            job.records_written = written
            job.records_failed = failed
            job.status = "succeeded"
            job.completed_at = utcnow()
            integration.last_sync_at = utcnow()
            return {
                "status": job.status,
                "records_read": read_count,
                "records_written": written,
                "records_failed": failed,
                "cursor": last_successful_cursor,
            }
        except ConnectorError as exc:
            job.status = "failed"
            job.error_detail = exc.message
            job.records_read = read_count
            job.records_written = written
            job.records_failed = failed
            job.completed_at = utcnow()
            if checkpoint is not None:
                checkpoint.cursor = last_successful_cursor
            raise

    result = _run(payload["organization_id"], inner)
    return dict(result)
