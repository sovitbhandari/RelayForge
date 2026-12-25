import asyncio
from datetime import timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import text
from temporalio.client import Client
from temporalio.exceptions import WorkflowAlreadyStartedError

from relayforge.config import Settings, get_settings
from relayforge.db import SessionLocal, apply_rls_context
from relayforge.models import Event, OutboxMessage, SyncJob
from relayforge.security import utcnow


async def connect_temporal(settings: Settings | None = None) -> Client:
    settings = settings or get_settings()
    return await Client.connect(settings.temporal_address, namespace=settings.temporal_namespace)


async def dispatch_once(client: Client, settings: Settings | None = None) -> int:
    settings = settings or get_settings()
    session = SessionLocal()
    dispatched = 0
    try:
        session.begin()
        apply_rls_context(session)
        rows = session.execute(text("SELECT * FROM app.claim_outbox(:limit)"), {"limit": 10}).mappings().all()
        sync_rows = session.execute(text("SELECT * FROM app.claim_sync_jobs(:limit)"), {"limit": 10}).mappings().all()
        session.commit()
    except Exception:
        session.rollback()
        session.close()
        raise

    for row in rows:
        organization_id = row["organization_id"]
        payload: dict[str, Any] = dict(row["payload"])
        workflow_id = f"support-{organization_id}-{row['event_id']}"
        try:
            await client.start_workflow(
                "SupportInvestigationWorkflow",
                {
                    **payload,
                    "temporal_workflow_id": workflow_id,
                    "approval_timeout_seconds": settings.approval_ttl_seconds,
                },
                id=workflow_id,
                task_queue=settings.temporal_task_queue,
            )
            _mark_outbox(
                UUID(str(row["id"])),
                UUID(str(organization_id)),
                UUID(str(row["event_id"])),
                "dispatched",
                None,
            )
            dispatched += 1
        except WorkflowAlreadyStartedError:
            _mark_outbox(
                UUID(str(row["id"])),
                UUID(str(organization_id)),
                UUID(str(row["event_id"])),
                "dispatched",
                None,
            )
            dispatched += 1
        except Exception as exc:
            _mark_retry(UUID(str(row["id"])), UUID(str(organization_id)), str(exc), int(row["attempts"]))
    for row in sync_rows:
        organization_id = row["organization_id"]
        workflow_id = f"sync-{organization_id}-{row['id']}"
        try:
            await client.start_workflow(
                "SyncIntegrationWorkflow",
                {"job_id": str(row["id"]), "organization_id": str(organization_id)},
                id=workflow_id,
                task_queue=settings.temporal_task_queue,
            )
            _mark_sync_job(UUID(str(row["id"])), UUID(str(organization_id)), "queued", None)
            dispatched += 1
        except WorkflowAlreadyStartedError:
            _mark_sync_job(UUID(str(row["id"])), UUID(str(organization_id)), "queued", None)
            dispatched += 1
        except Exception as exc:
            _mark_sync_job(UUID(str(row["id"])), UUID(str(organization_id)), "pending", str(exc))
    session.close()
    return dispatched


def _mark_sync_job(job_id: UUID, organization_id: UUID, status: str, error: str | None) -> None:
    session = SessionLocal()
    try:
        session.begin()
        apply_rls_context(session, organization_id=organization_id)
        job = session.get(SyncJob, job_id)
        if job is not None and job.status in {"dispatching", "pending", "queued"}:
            job.status = status
            job.error_detail = error[:2000] if error else None
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def _mark_outbox(message_id: UUID, organization_id: UUID, event_id: UUID, status: str, error: str | None) -> None:
    session = SessionLocal()
    try:
        session.begin()
        apply_rls_context(session, organization_id=organization_id)
        message = session.get(OutboxMessage, message_id)
        if message is not None:
            message.status = status
            message.dispatched_at = utcnow()
            message.last_error = error
        event = session.get(Event, event_id)
        if event is not None and status == "dispatched":
            event.processing_status = "scheduled"
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def _mark_retry(message_id: UUID, organization_id: UUID, error: str, attempts: int) -> None:
    session = SessionLocal()
    try:
        session.begin()
        apply_rls_context(session, organization_id=organization_id)
        message = session.get(OutboxMessage, message_id)
        if message is not None:
            message.last_error = error[:2000]
            if attempts >= 8:
                message.status = "dead_letter"
            else:
                message.status = "pending"
                message.available_at = utcnow() + timedelta(seconds=min(30, 2**attempts))
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


async def run_dispatcher_loop(stop_event: asyncio.Event | None = None) -> None:
    settings = get_settings()
    client = await connect_temporal(settings)
    while stop_event is None or not stop_event.is_set():
        try:
            await dispatch_once(client, settings)
        except Exception:
            await asyncio.sleep(settings.outbox_poll_interval_seconds)
            continue
        await asyncio.sleep(settings.outbox_poll_interval_seconds)
