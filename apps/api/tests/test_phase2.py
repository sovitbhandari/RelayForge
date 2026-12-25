import asyncio
import time
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from temporalio.client import Client
from temporalio.worker import Worker

from relayforge.config import get_settings
from relayforge.execution.activities import (
    create_approval_activity,
    execute_approved_action_activity,
    fail_step_activity,
    finalize_execution_activity,
    investigate_activity,
    retrieve_customer_activity,
    retrieve_ticket_activity,
    search_incidents_activity,
    search_knowledge_activity,
    start_execution_activity,
)
from relayforge.execution.dispatcher import dispatch_once
from relayforge.execution.sync_activities import run_sync_job_activity
from relayforge.execution.sync_workflow import SyncIntegrationWorkflow
from relayforge.execution.workflow import SupportInvestigationWorkflow
from relayforge.workflow_schema import SUPPORT_INVESTIGATION_V1, validate_workflow_definition
from tests.conftest import auth_header, login_user, register_user


def _create_org(client: TestClient, tokens: dict, name: str, slug: str) -> dict:
    response = client.post("/api/v1/organizations", headers=auth_header(tokens), json={"name": name, "slug": slug})
    assert response.status_code == 201, response.text
    return response.json()


def _require_runtime() -> None:
    settings = get_settings()
    try:
        health = httpx.get(f"{settings.northstar_sim_url}/health", timeout=2.0)
        assert health.status_code == 200
    except Exception as exc:  # pragma: no cover
        pytest.fail(f"Simulated Northstar API is required for Phase 2 tests: {exc}")
    try:
        asyncio.run(Client.connect(settings.temporal_address, namespace=settings.temporal_namespace))
    except Exception as exc:  # pragma: no cover
        pytest.fail(f"Temporal is required for Phase 2 tests: {exc}")


@pytest.fixture
def runtime_ready() -> None:
    _require_runtime()
    httpx.post(f"{get_settings().northstar_sim_url}/sim/v1/admin/reset", timeout=5.0)
    yield
    httpx.post(f"{get_settings().northstar_sim_url}/sim/v1/admin/reset", timeout=5.0)


class WorkerRuntime:
    def __init__(self) -> None:
        self._thread = None
        self._loop = None
        self._stop = None

    def start(self) -> None:
        import threading

        settings = get_settings()

        async def _run(stop: asyncio.Event) -> None:
            client = await Client.connect(settings.temporal_address, namespace=settings.temporal_namespace)
            worker = Worker(
                client,
                task_queue=settings.temporal_task_queue,
                workflows=[SupportInvestigationWorkflow, SyncIntegrationWorkflow],
                activity_executor=ThreadPoolExecutor(max_workers=8),
                activities=[
                    start_execution_activity,
                    retrieve_ticket_activity,
                    retrieve_customer_activity,
                    search_knowledge_activity,
                    search_incidents_activity,
                    investigate_activity,
                    create_approval_activity,
                    execute_approved_action_activity,
                    finalize_execution_activity,
                    fail_step_activity,
                    run_sync_job_activity,
                ],
            )
            async with worker:
                while not stop.is_set():
                    await dispatch_once(client, settings)
                    await asyncio.sleep(0.2)

        self._loop = asyncio.new_event_loop()
        self._stop = asyncio.Event()

        def runner() -> None:
            asyncio.set_event_loop(self._loop)
            self._loop.run_until_complete(_run(self._stop))

        self._thread = threading.Thread(target=runner, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._loop is not None and self._stop is not None:
            self._loop.call_soon_threadsafe(self._stop.set)
        if self._thread is not None:
            self._thread.join(timeout=8)
        self._thread = None
        self._loop = None
        self._stop = None


@pytest.fixture
def worker_runtime(runtime_ready):
    runtime = WorkerRuntime()
    runtime.start()
    yield runtime
    runtime.stop()


def _wait_for(predicate, timeout: float = 30.0):
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        last = predicate()
        if last:
            return last
        time.sleep(0.4)
    raise AssertionError(f"Condition not met. Last value: {last}")


def test_workflow_schema_accepts_support_definition() -> None:
    parsed = validate_workflow_definition(SUPPORT_INVESTIGATION_V1)
    assert parsed.workflow_id == "support-investigation"
    assert parsed.steps[-1].type == "connector.action"


def test_valid_event_ingestion_and_duplicate_dedup(client: TestClient) -> None:
    user = register_user(client, "ingest-owner@example.com")
    tokens = login_user(client, user["email"], user["password"])
    org = _create_org(client, tokens, "Ingest Org", "ingest-org")
    payload = {
        "source": "northstar-support",
        "source_event_id": "evt-1",
        "event_type": "support.ticket.created",
        "ticket_id": "NS-1001",
    }
    first = client.post("/api/v1/events", headers=auth_header(tokens, org["id"]), json=payload)
    assert first.status_code == 202, first.text
    assert first.json()["duplicate"] is False
    assert first.json()["processing_status"] == "queued"
    second = client.post("/api/v1/events", headers=auth_header(tokens, org["id"]), json=payload)
    assert second.status_code == 202, second.text
    assert second.json()["duplicate"] is True
    assert second.json()["id"] == first.json()["id"]


def test_invalid_event_rejected(client: TestClient) -> None:
    user = register_user(client, "invalid-event@example.com")
    tokens = login_user(client, user["email"], user["password"])
    org = _create_org(client, tokens, "Invalid Org", "invalid-org")
    response = client.post(
        "/api/v1/events",
        headers=auth_header(tokens, org["id"]),
        json={"source_event_id": "evt-bad", "event_type": "support.ticket.deleted", "ticket_id": "NS-1001"},
    )
    assert response.status_code == 422


def test_cross_tenant_event_isolation(client: TestClient) -> None:
    alice = register_user(client, "event-alice@example.com")
    bob = register_user(client, "event-bob@example.com")
    alice_tokens = login_user(client, alice["email"], alice["password"])
    bob_tokens = login_user(client, bob["email"], bob["password"])
    org_a = _create_org(client, alice_tokens, "Event A", "event-a")
    org_b = _create_org(client, bob_tokens, "Event B", "event-b")
    created = client.post(
        "/api/v1/events",
        headers=auth_header(alice_tokens, org_a["id"]),
        json={"source_event_id": "evt-a", "ticket_id": "NS-1001", "event_type": "support.ticket.created"},
    )
    assert created.status_code == 202
    bob_list = client.get("/api/v1/events", headers=auth_header(bob_tokens, org_a["id"]))
    assert bob_list.status_code == 404
    bob_own = client.get("/api/v1/events", headers=auth_header(bob_tokens, org_b["id"]))
    assert bob_own.status_code == 200
    assert bob_own.json() == []


def test_knowledge_retrieval_is_tenant_isolated(client: TestClient) -> None:
    alice = register_user(client, "docs-alice@example.com")
    bob = register_user(client, "docs-bob@example.com")
    alice_tokens = login_user(client, alice["email"], alice["password"])
    bob_tokens = login_user(client, bob["email"], bob["password"])
    org_a = _create_org(client, alice_tokens, "Docs A", "docs-a")
    org_b = _create_org(client, bob_tokens, "Docs B", "docs-b")
    created = client.post(
        "/api/v1/documents",
        headers=auth_header(alice_tokens, org_a["id"]),
        json={"title": "SSO login troubleshooting", "content": "Reset the SSO session cookie.", "source": "test"},
    )
    assert created.status_code == 201, created.text
    alice_search = client.get("/api/v1/documents/search?q=SSO", headers=auth_header(alice_tokens, org_a["id"]))
    bob_search = client.get("/api/v1/documents/search?q=SSO", headers=auth_header(bob_tokens, org_b["id"]))
    assert alice_search.status_code == 200
    assert any(item["title"] == "SSO login troubleshooting" for item in alice_search.json()["items"])
    assert bob_search.status_code == 200
    assert bob_search.json()["items"] == []


def test_invalid_ai_output_fails_closed(client: TestClient, worker_runtime) -> None:
    user = register_user(client, "ai-owner@example.com")
    tokens = login_user(client, user["email"], user["password"])
    org = _create_org(client, tokens, "AI Org", "ai-org")
    client.post(
        "/api/v1/documents",
        headers=auth_header(tokens, org["id"]),
        json={"title": "API authentication errors", "content": "401 means missing token.", "source": "test"},
    )
    submitted = client.post(
        "/api/v1/events",
        headers=auth_header(tokens, org["id"]),
        json={
            "source_event_id": f"evt-{uuid4().hex[:8]}",
            "ticket_id": "NS-INVALID-AI",
            "event_type": "support.ticket.created",
        },
    )
    assert submitted.status_code == 202, submitted.text

    def failed():
        executions = client.get("/api/v1/executions", headers=auth_header(tokens, org["id"])).json()
        return executions[0] if executions and executions[0]["status"] == "failed" else None

    execution = _wait_for(failed, timeout=40)
    assert execution["status"] == "failed"
    approvals = client.get("/api/v1/approvals", headers=auth_header(tokens, org["id"]))
    assert approvals.json() == []


def test_successful_workflow_approval_and_single_action(client: TestClient, worker_runtime) -> None:
    owner = register_user(client, "flow-owner@example.com")
    approver = register_user(client, "flow-approver@example.com")
    owner_tokens = login_user(client, owner["email"], owner["password"])
    org = _create_org(client, owner_tokens, "Northstar Software", "northstar-software")
    added = client.post(
        "/api/v1/memberships",
        headers=auth_header(owner_tokens, org["id"]),
        json={"email": approver["email"], "role": "Approver"},
    )
    assert added.status_code == 201, added.text
    client.post(
        "/api/v1/documents",
        headers=auth_header(owner_tokens, org["id"]),
        json={
            "title": "SSO login troubleshooting",
            "content": "Reset the SSO session and verify IdP metadata.",
            "source": "test",
        },
    )
    source_event_id = f"evt-{uuid4().hex[:8]}"
    submitted = client.post(
        "/api/v1/events",
        headers=auth_header(owner_tokens, org["id"]),
        json={"source_event_id": source_event_id, "ticket_id": "NS-1001", "event_type": "support.ticket.created"},
    )
    assert submitted.status_code == 202, submitted.text

    def pending():
        approvals = client.get("/api/v1/approvals", headers=auth_header(owner_tokens, org["id"])).json()
        return approvals[0] if approvals and approvals[0]["status"] == "pending" else None

    approval = _wait_for(pending, timeout=40)
    assert approval["evidence"]
    assert approval["action_params"]["ticket_id"] == "NS-1001"

    viewer = register_user(client, "flow-viewer@example.com")
    client.post(
        "/api/v1/memberships",
        headers=auth_header(owner_tokens, org["id"]),
        json={"email": viewer["email"], "role": "Viewer"},
    )
    viewer_tokens = login_user(client, viewer["email"], viewer["password"])
    denied = client.post(
        f"/api/v1/approvals/{approval['id']}/approve",
        headers=auth_header(viewer_tokens, org["id"]),
        json={},
    )
    assert denied.status_code == 403

    approver_tokens = login_user(client, approver["email"], approver["password"])
    approved = client.post(
        f"/api/v1/approvals/{approval['id']}/approve",
        headers=auth_header(approver_tokens, org["id"]),
        json={"action_params": approval["action_params"]},
    )
    assert approved.status_code == 200, approved.text
    duplicate = client.post(
        f"/api/v1/approvals/{approval['id']}/approve",
        headers=auth_header(approver_tokens, org["id"]),
        json={"action_params": approval["action_params"]},
    )
    assert duplicate.status_code == 200

    def succeeded():
        executions = client.get("/api/v1/executions", headers=auth_header(owner_tokens, org["id"])).json()
        return executions[0] if executions and executions[0]["status"] == "succeeded" else None

    execution = _wait_for(succeeded, timeout=40)
    detail = client.get(f"/api/v1/executions/{execution['id']}", headers=auth_header(owner_tokens, org["id"]))
    assert detail.status_code == 200
    step_keys = [step["step_key"] for step in detail.json()["steps"]]
    assert "retrieve_ticket" in step_keys
    assert "investigate" in step_keys
    assert "update_ticket" in step_keys

    actions = httpx.get(f"{get_settings().northstar_sim_url}/sim/v1/actions", timeout=5.0).json()["items"]
    matching = [item for item in actions if item["ticket_id"] == "NS-1001"]
    assert len(matching) == 1

    replay = client.post(
        "/api/v1/events",
        headers=auth_header(owner_tokens, org["id"]),
        json={"source_event_id": source_event_id, "ticket_id": "NS-1001", "event_type": "support.ticket.created"},
    )
    assert replay.json()["duplicate"] is True
    executions = client.get("/api/v1/executions", headers=auth_header(owner_tokens, org["id"])).json()
    assert len(executions) == 1


def test_rejection_does_not_write_external_action(client: TestClient, worker_runtime) -> None:
    owner = register_user(client, "reject-owner@example.com")
    tokens = login_user(client, owner["email"], owner["password"])
    org = _create_org(client, tokens, "Reject Org", "reject-org")
    client.post(
        "/api/v1/documents",
        headers=auth_header(tokens, org["id"]),
        json={"title": "API rate limit guidance", "content": "HTTP 429 requires backoff.", "source": "test"},
    )
    client.post(
        "/api/v1/events",
        headers=auth_header(tokens, org["id"]),
        json={
            "source_event_id": f"evt-{uuid4().hex[:8]}",
            "ticket_id": "NS-1002",
            "event_type": "support.ticket.created",
        },
    )

    def pending():
        approvals = client.get("/api/v1/approvals", headers=auth_header(tokens, org["id"])).json()
        return approvals[0] if approvals else None

    approval = _wait_for(pending, timeout=40)
    rejected = client.post(
        f"/api/v1/approvals/{approval['id']}/reject",
        headers=auth_header(tokens, org["id"]),
        json={"comment": "Need more evidence"},
    )
    assert rejected.status_code == 200, rejected.text

    def finished():
        executions = client.get("/api/v1/executions", headers=auth_header(tokens, org["id"])).json()
        return executions[0] if executions and executions[0]["status"] == "rejected" else None

    _wait_for(finished, timeout=40)
    actions = httpx.get(f"{get_settings().northstar_sim_url}/sim/v1/actions", timeout=5.0).json()["items"]
    assert actions == []


def test_modified_parameters_invalidate_approval(client: TestClient, worker_runtime) -> None:
    owner = register_user(client, "mutate-owner@example.com")
    tokens = login_user(client, owner["email"], owner["password"])
    org = _create_org(client, tokens, "Mutate Org", "mutate-org")
    client.post(
        "/api/v1/documents",
        headers=auth_header(tokens, org["id"]),
        json={"title": "SSO login troubleshooting", "content": "Reset the SSO session.", "source": "test"},
    )
    client.post(
        "/api/v1/events",
        headers=auth_header(tokens, org["id"]),
        json={
            "source_event_id": f"evt-{uuid4().hex[:8]}",
            "ticket_id": "NS-1001",
            "event_type": "support.ticket.created",
        },
    )

    def pending():
        approvals = client.get("/api/v1/approvals", headers=auth_header(tokens, org["id"])).json()
        return approvals[0] if approvals else None

    approval = _wait_for(pending, timeout=40)
    mutated = dict(approval["action_params"])
    mutated["body"] = "This body was changed after the recommendation."
    response = client.post(
        f"/api/v1/approvals/{approval['id']}/approve",
        headers=auth_header(tokens, org["id"]),
        json={"action_params": mutated},
    )
    assert response.status_code == 409
    current = client.get(f"/api/v1/approvals/{approval['id']}", headers=auth_header(tokens, org["id"]))
    assert current.json()["status"] == "invalidated"


def test_expired_approval_cannot_be_approved(client: TestClient, worker_runtime, migrator_engine) -> None:
    owner = register_user(client, "expire-owner@example.com")
    tokens = login_user(client, owner["email"], owner["password"])
    org = _create_org(client, tokens, "Expire Org", "expire-org")
    client.post(
        "/api/v1/documents",
        headers=auth_header(tokens, org["id"]),
        json={"title": "SSO login troubleshooting", "content": "Reset the SSO session.", "source": "test"},
    )
    client.post(
        "/api/v1/events",
        headers=auth_header(tokens, org["id"]),
        json={
            "source_event_id": f"evt-{uuid4().hex[:8]}",
            "ticket_id": "NS-1001",
            "event_type": "support.ticket.created",
        },
    )

    def pending():
        approvals = client.get("/api/v1/approvals", headers=auth_header(tokens, org["id"])).json()
        return approvals[0] if approvals else None

    approval = _wait_for(pending, timeout=40)
    from sqlalchemy import text

    with migrator_engine.begin() as connection:
        connection.execute(
            text("UPDATE approval_requests SET expires_at = now() - interval '1 minute' WHERE id = CAST(:id AS uuid)"),
            {"id": approval["id"]},
        )
    expired = client.post(
        f"/api/v1/approvals/{approval['id']}/approve",
        headers=auth_header(tokens, org["id"]),
        json={},
    )
    assert expired.status_code == 409


def test_external_retry_and_lost_response_reconcile(client: TestClient, worker_runtime) -> None:
    settings = get_settings()
    httpx.post(
        f"{settings.northstar_sim_url}/sim/v1/admin/scenario",
        json={"failure_mode": "lost_response"},
        timeout=5.0,
    )
    owner = register_user(client, "retry-owner@example.com")
    tokens = login_user(client, owner["email"], owner["password"])
    org = _create_org(client, tokens, "Retry Org", "retry-org")
    client.post(
        "/api/v1/documents",
        headers=auth_header(tokens, org["id"]),
        json={"title": "SSO login troubleshooting", "content": "Reset the SSO session.", "source": "test"},
    )
    client.post(
        "/api/v1/events",
        headers=auth_header(tokens, org["id"]),
        json={
            "source_event_id": f"evt-{uuid4().hex[:8]}",
            "ticket_id": "NS-1001",
            "event_type": "support.ticket.created",
        },
    )

    def pending():
        approvals = client.get("/api/v1/approvals", headers=auth_header(tokens, org["id"])).json()
        return approvals[0] if approvals else None

    approval = _wait_for(pending, timeout=40)
    approved = client.post(
        f"/api/v1/approvals/{approval['id']}/approve",
        headers=auth_header(tokens, org["id"]),
        json={"action_params": approval["action_params"]},
    )
    assert approved.status_code == 200, approved.text

    def succeeded():
        executions = client.get("/api/v1/executions", headers=auth_header(tokens, org["id"])).json()
        return executions[0] if executions and executions[0]["status"] == "succeeded" else None

    _wait_for(succeeded, timeout=40)
    actions = httpx.get(f"{settings.northstar_sim_url}/sim/v1/actions", timeout=5.0).json()["items"]
    assert len(actions) == 1


def test_workflow_recovers_after_worker_restart(client: TestClient, worker_runtime: WorkerRuntime) -> None:
    owner = register_user(client, "restart-owner@example.com")
    tokens = login_user(client, owner["email"], owner["password"])
    org = _create_org(client, tokens, "Restart Org", "restart-org")
    client.post(
        "/api/v1/documents",
        headers=auth_header(tokens, org["id"]),
        json={"title": "SSO login troubleshooting", "content": "Reset the SSO session.", "source": "test"},
    )
    submitted = client.post(
        "/api/v1/events",
        headers=auth_header(tokens, org["id"]),
        json={
            "source_event_id": f"evt-{uuid4().hex[:8]}",
            "ticket_id": "NS-1001",
            "event_type": "support.ticket.created",
        },
    )
    assert submitted.status_code == 202, submitted.text

    def pending():
        approvals = client.get("/api/v1/approvals", headers=auth_header(tokens, org["id"])).json()
        return approvals[0] if approvals and approvals[0]["status"] == "pending" else None

    approval = _wait_for(pending, timeout=40)
    worker_runtime.stop()
    worker_runtime.start()
    approved = client.post(
        f"/api/v1/approvals/{approval['id']}/approve",
        headers=auth_header(tokens, org["id"]),
        json={"action_params": approval["action_params"]},
    )
    assert approved.status_code == 200, approved.text

    def succeeded():
        executions = client.get("/api/v1/executions", headers=auth_header(tokens, org["id"])).json()
        return executions[0] if executions and executions[0]["status"] == "succeeded" else None

    _wait_for(succeeded, timeout=40)
    actions = httpx.get(f"{get_settings().northstar_sim_url}/sim/v1/actions", timeout=5.0).json()["items"]
    assert len(actions) == 1


def test_temporary_support_failure_is_retried(client: TestClient, worker_runtime: WorkerRuntime) -> None:
    settings = get_settings()
    httpx.post(
        f"{settings.northstar_sim_url}/sim/v1/admin/scenario",
        json={"failure_mode": "temporary"},
        timeout=5.0,
    )
    owner = register_user(client, "tempfail-owner@example.com")
    tokens = login_user(client, owner["email"], owner["password"])
    org = _create_org(client, tokens, "Temp Fail Org", "temp-fail-org")
    client.post(
        "/api/v1/documents",
        headers=auth_header(tokens, org["id"]),
        json={"title": "SSO login troubleshooting", "content": "Reset the SSO session.", "source": "test"},
    )
    client.post(
        "/api/v1/events",
        headers=auth_header(tokens, org["id"]),
        json={
            "source_event_id": f"evt-{uuid4().hex[:8]}",
            "ticket_id": "NS-1001",
            "event_type": "support.ticket.created",
        },
    )

    def pending():
        approvals = client.get("/api/v1/approvals", headers=auth_header(tokens, org["id"])).json()
        return approvals[0] if approvals and approvals[0]["status"] == "pending" else None

    approval = _wait_for(pending, timeout=40)
    assert approval["target_resource"] == "ticket:NS-1001"
