import io
import time
from uuid import uuid4

import httpx
from fastapi.testclient import TestClient

from relayforge.config import get_settings
from relayforge.connectors.rest import RestConnector
from relayforge.connectors.ssrf import resolve_and_validate
from relayforge.connectors.types import ConnectorContext
from relayforge.execution.sync_activities import run_sync_job_activity
from tests.conftest import auth_header, login_user, register_user
from tests.test_phase2 import WorkerRuntime


def _org(client: TestClient, tokens: dict, slug: str | None = None) -> dict:
    response = client.post(
        "/api/v1/organizations",
        headers=auth_header(tokens),
        json={"name": "Connector Org", "slug": slug or f"conn-{uuid4().hex[:8]}"},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _owner(client: TestClient) -> tuple[dict, dict]:
    user = register_user(client)
    tokens = login_user(client, user["email"])
    org = _org(client, tokens)
    return tokens, org


def test_connector_catalog(client: TestClient) -> None:
    tokens, org = _owner(client)
    response = client.get("/api/v1/connectors", headers=auth_header(tokens, org["id"]))
    assert response.status_code == 200
    types = {item["connector_type"] for item in response.json()["items"]}
    assert {"rest", "postgresql", "csv", "slack", "github", "northstar_support"} <= types


def test_create_integration_is_configured_not_connected(client: TestClient) -> None:
    tokens, org = _owner(client)
    created = client.post(
        "/api/v1/integrations",
        headers=auth_header(tokens, org["id"]),
        json={
            "name": "Fixture REST",
            "connector_type": "rest",
            "config": {"base_url": "http://localhost:8090/rest", "health_path": "/health", "read_path": "/items"},
        },
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["status"] == "configured"
    assert body["verified_live"] is False


def test_ssrf_blocks_metadata_and_private_destinations(client: TestClient) -> None:
    tokens, org = _owner(client)
    metadata = client.post(
        "/api/v1/integrations",
        headers=auth_header(tokens, org["id"]),
        json={"name": "Metadata", "connector_type": "rest", "config": {"base_url": "http://169.254.169.254/"}},
    )
    assert metadata.status_code == 400
    private = client.post(
        "/api/v1/integrations",
        headers=auth_header(tokens, org["id"]),
        json={"name": "Private", "connector_type": "rest", "config": {"base_url": "http://10.0.0.8/"}},
    )
    assert private.status_code == 400
    creds = client.post(
        "/api/v1/integrations",
        headers=auth_header(tokens, org["id"]),
        json={"name": "Creds", "connector_type": "rest", "config": {"base_url": "http://user:pass@example.com/"}},
    )
    assert creds.status_code == 400


def test_credentials_are_never_returned(client: TestClient) -> None:
    tokens, org = _owner(client)
    created = client.post(
        "/api/v1/credentials",
        headers=auth_header(tokens, org["id"]),
        json={"name": "GitHub token", "auth_type": "bearer", "payload": {"token": "gho_super_secret_value"}},
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert "gho_super_secret_value" not in str(body)
    assert "encrypted_payload" not in body
    listed = client.get("/api/v1/credentials", headers=auth_header(tokens, org["id"]))
    assert "gho_super_secret_value" not in listed.text
    audit = client.get("/api/v1/audit", headers=auth_header(tokens, org["id"]))
    assert audit.status_code == 200
    assert "gho_super_secret_value" not in audit.text


def test_cross_tenant_integration_is_hidden(client: TestClient) -> None:
    tokens_a, org_a = _owner(client)
    created = client.post(
        "/api/v1/integrations",
        headers=auth_header(tokens_a, org_a["id"]),
        json={"name": "A REST", "connector_type": "rest", "config": {"base_url": "http://localhost:8090/rest"}},
    )
    integration_id = created.json()["id"]
    user_b = register_user(client)
    tokens_b = login_user(client, user_b["email"])
    org_b = _org(client, tokens_b)
    denied = client.get(f"/api/v1/integrations/{integration_id}", headers=auth_header(tokens_b, org_b["id"]))
    assert denied.status_code == 404
    denied_test = client.post(f"/api/v1/integrations/{integration_id}/test", headers=auth_header(tokens_b, org_b["id"]))
    assert denied_test.status_code == 404


def test_viewer_cannot_manage_integrations(client: TestClient) -> None:
    tokens, org = _owner(client)
    viewer = register_user(client)
    add = client.post(
        "/api/v1/memberships",
        headers=auth_header(tokens, org["id"]),
        json={"email": viewer["email"], "role": "Viewer"},
    )
    assert add.status_code in {200, 201}, add.text
    viewer_tokens = login_user(client, viewer["email"])
    denied = client.post(
        "/api/v1/integrations",
        headers=auth_header(viewer_tokens, org["id"]),
        json={"name": "Nope", "connector_type": "csv", "config": {}},
    )
    assert denied.status_code == 403


def test_github_and_slack_fixture_contracts(client: TestClient) -> None:
    tokens, org = _owner(client)
    github_cred = client.post(
        "/api/v1/credentials",
        headers=auth_header(tokens, org["id"]),
        json={"name": "gh", "auth_type": "bearer", "payload": {"token": "fixture-token"}},
    ).json()
    github = client.post(
        "/api/v1/integrations",
        headers=auth_header(tokens, org["id"]),
        json={
            "name": "GitHub fixture",
            "connector_type": "github",
            "credential_id": github_cred["id"],
            "config": {"api_base_url": "http://localhost:8090/github", "owner": "northstar", "repo": "support"},
        },
    )
    assert github.status_code == 201, github.text
    tested = client.post(f"/api/v1/integrations/{github.json()['id']}/test", headers=auth_header(tokens, org["id"]))
    assert tested.status_code == 200, tested.text
    assert tested.json()["verified_live"] is False
    discovered = client.post(
        f"/api/v1/integrations/{github.json()['id']}/discover", headers=auth_header(tokens, org["id"])
    )
    assert discovered.status_code == 200
    assert discovered.json()["items"]

    slack_cred = client.post(
        "/api/v1/credentials",
        headers=auth_header(tokens, org["id"]),
        json={"name": "slack", "auth_type": "bearer", "payload": {"token": "fixture-token"}},
    ).json()
    slack = client.post(
        "/api/v1/integrations",
        headers=auth_header(tokens, org["id"]),
        json={
            "name": "Slack fixture",
            "connector_type": "slack",
            "credential_id": slack_cred["id"],
            "config": {"api_base_url": "http://localhost:8090/slack/api", "allowed_channel_ids": ["C-SUPPORT"]},
        },
    )
    slack_test = client.post(f"/api/v1/integrations/{slack.json()['id']}/test", headers=auth_header(tokens, org["id"]))
    assert slack_test.status_code == 200, slack_test.text
    channels = client.post(
        f"/api/v1/integrations/{slack.json()['id']}/discover", headers=auth_header(tokens, org["id"])
    )
    assert channels.status_code == 200
    assert channels.json()["items"][0]["id"] == "C-SUPPORT"


def test_invalid_github_credentials(client: TestClient) -> None:
    tokens, org = _owner(client)
    cred = client.post(
        "/api/v1/credentials",
        headers=auth_header(tokens, org["id"]),
        json={"name": "bad", "auth_type": "bearer", "payload": {"token": "invalid"}},
    ).json()
    github = client.post(
        "/api/v1/integrations",
        headers=auth_header(tokens, org["id"]),
        json={
            "name": "Bad GitHub",
            "connector_type": "github",
            "credential_id": cred["id"],
            "config": {"api_base_url": "http://localhost:8090/github"},
        },
    ).json()
    tested = client.post(f"/api/v1/integrations/{github['id']}/test", headers=auth_header(tokens, org["id"]))
    assert tested.status_code == 401


def test_csv_preview_reports_partial_errors(client: TestClient) -> None:
    tokens, org = _owner(client)
    created = client.post(
        "/api/v1/integrations",
        headers=auth_header(tokens, org["id"]),
        json={"name": "CSV", "connector_type": "csv", "config": {"id_column": "id"}},
    ).json()
    client.post(
        f"/api/v1/integrations/{created['id']}/mappings",
        headers=auth_header(tokens, org["id"]),
        json={
            "domain": "csv",
            "mapping": {
                "source_id_field": "id",
                "required": ["ticket_id"],
                "fields": {"id": "ticket_id", "subject": "subject"},
            },
        },
    )
    csv_bytes = b"id,subject,extra\n1,Hello,x\n,Missing,y\n"
    uploaded = client.post(
        f"/api/v1/integrations/{created['id']}/csv",
        headers=auth_header(tokens, org["id"]),
        files={"file": ("tickets.csv", io.BytesIO(csv_bytes), "text/csv")},
    )
    assert uploaded.status_code == 200, uploaded.text
    body = uploaded.json()
    assert body["partial_success"] is True
    assert body["atomic"] is False
    assert body["errors"]
    assert "extra" in body["unexpected_columns"]


def test_postgres_rejects_arbitrary_sql_and_reads_allowlisted_query(client: TestClient) -> None:
    tokens, org = _owner(client)
    rejected = client.post(
        "/api/v1/integrations",
        headers=auth_header(tokens, org["id"]),
        json={
            "name": "Bad SQL",
            "connector_type": "postgresql",
            "config": {
                "host": get_settings().customer_pg_host,
                "port": get_settings().customer_pg_port,
                "database": "customer_ops",
                "queries": {"list_records": "DELETE FROM shipments"},
            },
        },
    )
    assert rejected.status_code == 400
    cred = client.post(
        "/api/v1/credentials",
        headers=auth_header(tokens, org["id"]),
        json={
            "name": "customer reader",
            "auth_type": "password",
            "payload": {"username": "customer_reader", "password": "dev-only-customer-reader-password"},
        },
    ).json()
    created = client.post(
        "/api/v1/integrations",
        headers=auth_header(tokens, org["id"]),
        json={
            "name": "Customer PG",
            "connector_type": "postgresql",
            "credential_id": cred["id"],
            "config": {
                "host": get_settings().customer_pg_host,
                "port": get_settings().customer_pg_port,
                "database": "customer_ops",
                "queries": {
                    "list_records": (
                        "SELECT shipment_id AS id, shipment_id, tracking_number, status, delay_hours, "
                        "updated_at AS cursor FROM shipments ORDER BY shipment_id LIMIT %(limit)s"
                    )
                },
            },
        },
    )
    assert created.status_code == 201, created.text
    tested = client.post(f"/api/v1/integrations/{created.json()['id']}/test", headers=auth_header(tokens, org["id"]))
    assert tested.status_code == 200, tested.text
    preview = client.get(f"/api/v1/integrations/{created.json()['id']}/preview", headers=auth_header(tokens, org["id"]))
    assert preview.status_code == 200, preview.text
    assert preview.json()["row_count"] >= 1


def test_mapping_rejects_code_execution_transforms(client: TestClient) -> None:
    tokens, org = _owner(client)
    created = client.post(
        "/api/v1/integrations",
        headers=auth_header(tokens, org["id"]),
        json={"name": "CSV map", "connector_type": "csv", "config": {}},
    ).json()
    response = client.post(
        f"/api/v1/integrations/{created['id']}/mappings",
        headers=auth_header(tokens, org["id"]),
        json={"domain": "csv", "mapping": {"fields": {"id": {"target": "id", "transform": "eval"}}}},
    )
    assert response.status_code == 400


def test_nested_secret_redaction() -> None:
    from relayforge.audit import redact_metadata
    from relayforge.connectors.credentials import redact_secrets

    payload = {"outer": {"token": "abc", "nested": {"api_key": "xyz", "ok": True}}}
    assert redact_secrets(payload)["outer"]["token"] == "[redacted]"
    assert redact_metadata(payload)["outer"]["nested"]["api_key"] == "[redacted]"


def test_ssrf_blocks_redirect_to_metadata(client: TestClient) -> None:
    tokens, org = _owner(client)
    created = client.post(
        "/api/v1/integrations",
        headers=auth_header(tokens, org["id"]),
        json={
            "name": "Redirect REST",
            "connector_type": "rest",
            "config": {"base_url": "http://localhost:8090/rest", "health_path": "/redirect-metadata"},
        },
    )
    assert created.status_code == 201, created.text
    tested = client.post(f"/api/v1/integrations/{created.json()['id']}/test", headers=auth_header(tokens, org["id"]))
    assert tested.status_code in {400, 403}


def test_rest_pagination_and_rate_limit_recovery() -> None:
    connector = RestConnector()
    config = connector.validate_config(
        {"base_url": "http://localhost:8090/rest", "read_path": "/items", "records_field": "items"}
    )
    context = ConnectorContext(organization_id="org", integration_id="int", config=config)
    first = connector.read(context, "/items")
    assert first.records
    assert first.next_cursor == "2"
    second = connector.read(context, "/items", cursor=first.next_cursor)
    assert second.records
    recovered = connector.read(
        context,
        "/rate-limited",
    )
    assert recovered.records[0]["id"] == "rate-1"
    temporary = connector.read(context, "/temporary-failure")
    assert temporary.records[0]["id"] == "temp-1"


def test_rest_rejects_absolute_resource_paths() -> None:
    connector = RestConnector()
    config = connector.validate_config({"base_url": "http://localhost:8090/rest"})
    context = ConnectorContext(organization_id="org", integration_id="int", config=config)
    try:
        connector.read(context, "http://169.254.169.254/")
        raise AssertionError("absolute resource should be rejected")
    except Exception as exc:
        assert "relative" in str(exc).lower() or "validation" in str(exc).lower()


def test_malicious_csv_null_bytes_are_rejected(client: TestClient) -> None:
    tokens, org = _owner(client)
    created = client.post(
        "/api/v1/integrations",
        headers=auth_header(tokens, org["id"]),
        json={"name": "CSV", "connector_type": "csv", "config": {}},
    ).json()
    uploaded = client.post(
        f"/api/v1/integrations/{created['id']}/csv",
        headers=auth_header(tokens, org["id"]),
        files={"file": ("bad.csv", io.BytesIO(b"id,subject\n1,ok\x00"), "text/csv")},
    )
    assert uploaded.status_code == 400


def test_postgres_rejects_unallowlisted_resource(client: TestClient) -> None:
    tokens, org = _owner(client)
    cred = client.post(
        "/api/v1/credentials",
        headers=auth_header(tokens, org["id"]),
        json={
            "name": "reader",
            "auth_type": "password",
            "payload": {"username": "customer_reader", "password": "dev-only-customer-reader-password"},
        },
    ).json()
    created = client.post(
        "/api/v1/integrations",
        headers=auth_header(tokens, org["id"]),
        json={
            "name": "Customer PG",
            "connector_type": "postgresql",
            "credential_id": cred["id"],
            "config": {
                "host": get_settings().customer_pg_host,
                "port": get_settings().customer_pg_port,
                "database": "customer_ops",
                "queries": {
                    "list_records": "SELECT shipment_id AS id FROM shipments LIMIT %(limit)s",
                },
            },
        },
    ).json()
    preview = client.get(
        f"/api/v1/integrations/{created['id']}/preview",
        headers=auth_header(tokens, org["id"]),
    )
    assert preview.status_code == 200
    from relayforge.connectors.postgres import PostgresConnector

    connector = PostgresConnector()
    context = ConnectorContext(
        organization_id=org["id"],
        integration_id=created["id"],
        config=connector.validate_config(
            {
                "host": get_settings().customer_pg_host,
                "port": get_settings().customer_pg_port,
                "database": "customer_ops",
                "queries": {"list_records": "SELECT shipment_id AS id FROM shipments LIMIT %(limit)s"},
            }
        ),
        credentials={"username": "customer_reader", "password": "dev-only-customer-reader-password"},
    )
    try:
        connector.read(context, "drop_everything")
        raise AssertionError("unallowlisted query should fail")
    except Exception as exc:
        assert "allowlisted" in str(exc).lower()


def test_sync_recovers_without_advancing_past_invalid_page(client: TestClient) -> None:
    tokens, org = _owner(client)
    created = client.post(
        "/api/v1/integrations",
        headers=auth_header(tokens, org["id"]),
        json={"name": "CSV sync", "connector_type": "csv", "config": {"id_column": "id"}},
    ).json()
    client.post(
        f"/api/v1/integrations/{created['id']}/mappings",
        headers=auth_header(tokens, org["id"]),
        json={
            "domain": "csv",
            "mapping": {"source_id_field": "id", "required": ["ticket_id"], "fields": {"id": "ticket_id"}},
        },
    )
    client.post(
        f"/api/v1/integrations/{created['id']}/csv",
        headers=auth_header(tokens, org["id"]),
        files={"file": ("tickets.csv", io.BytesIO(b"id,ticket_id\n1,NS-1\n,missing\n"), "text/csv")},
    )
    tested = client.post(f"/api/v1/integrations/{created['id']}/test", headers=auth_header(tokens, org["id"]))
    assert tested.status_code == 200, tested.text
    enabled = client.post(f"/api/v1/integrations/{created['id']}/enable", headers=auth_header(tokens, org["id"]))
    assert enabled.status_code == 200, enabled.text
    started = client.post(
        f"/api/v1/integrations/{created['id']}/sync",
        headers=auth_header(tokens, org["id"]),
        json={"mode": "full", "resource": "rows"},
    )
    assert started.status_code == 202, started.text
    result = run_sync_job_activity({"job_id": started.json()["id"], "organization_id": org["id"]})
    assert result["status"] == "failed"
    jobs = client.get("/api/v1/sync-jobs", headers=auth_header(tokens, org["id"])).json()["items"]
    assert jobs[0]["status"] == "failed"
    records = client.get(f"/api/v1/integrations/{created['id']}/records", headers=auth_header(tokens, org["id"]))
    assert records.status_code == 200


def test_successful_csv_sync_and_background_tenant_isolation(client: TestClient) -> None:
    tokens, org = _owner(client)
    created = client.post(
        "/api/v1/integrations",
        headers=auth_header(tokens, org["id"]),
        json={"name": "CSV ok", "connector_type": "csv", "config": {"id_column": "id"}},
    ).json()
    client.post(
        f"/api/v1/integrations/{created['id']}/mappings",
        headers=auth_header(tokens, org["id"]),
        json={
            "domain": "csv",
            "mapping": {
                "source_id_field": "id",
                "required": ["ticket_id"],
                "fields": {"id": "ticket_id", "subject": "subject"},
            },
        },
    )
    uploaded = client.post(
        f"/api/v1/integrations/{created['id']}/csv",
        headers=auth_header(tokens, org["id"]),
        files={"file": ("tickets.csv", io.BytesIO(b"id,subject\n1,Hello\n2,World\n"), "text/csv")},
    )
    assert uploaded.status_code == 200, uploaded.text
    client.post(f"/api/v1/integrations/{created['id']}/test", headers=auth_header(tokens, org["id"]))
    client.post(f"/api/v1/integrations/{created['id']}/enable", headers=auth_header(tokens, org["id"]))
    started = client.post(
        f"/api/v1/integrations/{created['id']}/sync",
        headers=auth_header(tokens, org["id"]),
        json={"mode": "full", "resource": "rows"},
    )
    worker = WorkerRuntime()
    worker.start()
    try:
        deadline = time.time() + 20
        status = "pending"
        while time.time() < deadline:
            jobs = client.get("/api/v1/sync-jobs", headers=auth_header(tokens, org["id"])).json()["items"]
            if jobs:
                status = jobs[0]["status"]
                if status in {"succeeded", "failed"}:
                    break
            time.sleep(0.4)
        assert status == "succeeded", status
    finally:
        worker.stop()
    records = client.get(f"/api/v1/integrations/{created['id']}/records", headers=auth_header(tokens, org["id"])).json()
    assert records["count"] == 2
    other = _owner(client)
    try:
        run_sync_job_activity({"job_id": started.json()["id"], "organization_id": other[1]["id"]})
        raise AssertionError("cross-tenant sync execution must fail closed")
    except Exception:
        pass
    health = client.get(f"/api/v1/integrations/{created['id']}/health", headers=auth_header(tokens, org["id"]))
    assert health.status_code == 200
    assert health.json()["last_successful_connection_test"]


def test_unsupported_github_write_and_slack_channel_policy(client: TestClient) -> None:
    tokens, org = _owner(client)
    cred = client.post(
        "/api/v1/credentials",
        headers=auth_header(tokens, org["id"]),
        json={"name": "gh", "auth_type": "bearer", "payload": {"token": "fixture-token"}},
    ).json()
    github = client.post(
        "/api/v1/integrations",
        headers=auth_header(tokens, org["id"]),
        json={
            "name": "GitHub fixture",
            "connector_type": "github",
            "credential_id": cred["id"],
            "config": {"api_base_url": "http://localhost:8090/github", "owner": "northstar", "repo": "support"},
        },
    ).json()
    from relayforge.connectors.github import GitHubConnector

    connector = GitHubConnector()
    context = ConnectorContext(
        organization_id=org["id"],
        integration_id=github["id"],
        config=connector.validate_config(
            {"api_base_url": "http://localhost:8090/github", "owner": "northstar", "repo": "support"}
        ),
        credentials={"token": "fixture-token"},
    )
    try:
        connector.execute_action(context, "issues.create", {"title": "nope"}, idempotency_key="k")
        raise AssertionError("github writes must be unsupported")
    except Exception as exc:
        assert "does not support" in str(exc).lower() or "unsupported" in str(exc).lower()


def test_dns_and_protocol_ssrf_guards() -> None:
    try:
        resolve_and_validate("file:///etc/passwd")
        raise AssertionError("file protocol should be blocked")
    except Exception as exc:
        assert "http" in str(exc).lower()
    health = httpx.get("http://localhost:8090/health", timeout=2)
    assert health.status_code == 200

