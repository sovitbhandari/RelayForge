from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from relayforge.audit import redact_metadata
from tests.conftest import auth_header, login_user, register_user


def _create_org(client: TestClient, tokens: dict, name: str, slug: str) -> dict:
    response = client.post(
        "/api/v1/organizations",
        headers=auth_header(tokens),
        json={"name": name, "slug": slug},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _add_member(client: TestClient, tokens: dict, org_id: str, email: str, role: str) -> dict:
    response = client.post(
        "/api/v1/memberships",
        headers=auth_header(tokens, org_id),
        json={"email": email, "role": role},
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_cross_tenant_writes_are_denied(client: TestClient) -> None:
    alice = register_user(client, "alice-write@example.com")
    bob = register_user(client, "bob-write@example.com")
    alice_tokens = login_user(client, alice["email"], alice["password"])
    bob_tokens = login_user(client, bob["email"], bob["password"])
    org_a = _create_org(client, alice_tokens, "Write A", "write-a")
    org_b = _create_org(client, bob_tokens, "Write B", "write-b")

    patch_org = client.patch(
        f"/api/v1/organizations/{org_b['id']}",
        headers=auth_header(alice_tokens, org_b["id"]),
        json={"name": "Hijacked"},
    )
    assert patch_org.status_code == 404

    add_member = client.post(
        "/api/v1/memberships",
        headers=auth_header(alice_tokens, org_b["id"]),
        json={"email": alice["email"], "role": "Owner"},
    )
    assert add_member.status_code == 404

    create_key = client.post(
        "/api/v1/api-keys",
        headers=auth_header(alice_tokens, org_b["id"]),
        json={"name": "stolen", "role": "Viewer", "scopes": ["organization.read"]},
    )
    assert create_key.status_code == 404

    bob_members = client.get("/api/v1/memberships", headers=auth_header(bob_tokens, org_b["id"]))
    assert bob_members.status_code == 200
    membership_id = bob_members.json()[0]["id"]
    patch_member = client.patch(
        f"/api/v1/memberships/{membership_id}",
        headers=auth_header(alice_tokens, org_a["id"]),
        json={"role": "Viewer"},
    )
    assert patch_member.status_code == 404


def test_rls_blocks_cross_tenant_writes_for_app_role(client: TestClient, app_session) -> None:
    alice = register_user(client, "rls-write-alice@example.com")
    bob = register_user(client, "rls-write-bob@example.com")
    alice_tokens = login_user(client, alice["email"], alice["password"])
    bob_tokens = login_user(client, bob["email"], bob["password"])
    org_a = _create_org(client, alice_tokens, "RLS Write A", "rls-write-a")
    org_b = _create_org(client, bob_tokens, "RLS Write B", "rls-write-b")

    app_session.begin()
    app_session.execute(text("SELECT set_config('app.current_user_id', :value, true)"), {"value": ""})
    app_session.execute(
        text("SELECT set_config('app.current_organization_id', :value, true)"),
        {"value": org_a["id"]},
    )
    updated = app_session.execute(
        text("UPDATE organizations SET name = 'tampered' WHERE id = CAST(:id AS uuid)"),
        {"id": org_b["id"]},
    )
    app_session.rollback()
    assert updated.rowcount == 0

    remaining = client.get(
        f"/api/v1/organizations/{org_b['id']}",
        headers=auth_header(bob_tokens, org_b["id"]),
    )
    assert remaining.status_code == 200
    assert remaining.json()["name"] == "RLS Write B"


def test_pooled_connection_does_not_retain_tenant_context(app_engine) -> None:
    engine = create_engine(app_engine.url, pool_size=1, max_overflow=0)
    try:
        with engine.begin() as connection:
            connection.execute(
                text("SELECT set_config('app.current_organization_id', :value, true)"),
                {"value": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"},
            )
            during = connection.execute(text("SELECT current_setting('app.current_organization_id', true)")).scalar()
            assert during == "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
        with engine.begin() as connection:
            after = connection.execute(text("SELECT current_setting('app.current_organization_id', true)")).scalar()
            visible = connection.execute(text("SELECT count(*) FROM memberships")).scalar()
        assert after in ("", None)
        assert visible == 0
    finally:
        engine.dispose()


def test_app_role_cannot_bypass_rls(app_engine) -> None:
    with app_engine.connect() as connection:
        row = connection.execute(
            text("SELECT current_user, rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user")
        ).one()
    assert row.current_user == "relayforge_app"
    assert row.rolsuper is False
    assert row.rolbypassrls is False


def test_missing_organization_header_fails_closed(client: TestClient) -> None:
    user = register_user(client, "missing-org@example.com")
    tokens = login_user(client, user["email"], user["password"])
    _create_org(client, tokens, "Missing Org", "missing-org")
    response = client.get("/api/v1/memberships", headers=auth_header(tokens))
    assert response.status_code == 400


def test_administrator_cannot_assign_owner_role(client: TestClient) -> None:
    owner = register_user(client, "owner-escalation@example.com")
    admin = register_user(client, "admin-escalation@example.com")
    target = register_user(client, "target-escalation@example.com")
    owner_tokens = login_user(client, owner["email"], owner["password"])
    admin_tokens = login_user(client, admin["email"], admin["password"])
    org = _create_org(client, owner_tokens, "Escalation Org", "escalation-org")
    _add_member(client, owner_tokens, org["id"], admin["email"], "Administrator")
    _add_member(client, owner_tokens, org["id"], target["email"], "Viewer")

    denied = client.post(
        "/api/v1/memberships",
        headers=auth_header(admin_tokens, org["id"]),
        json={"email": target["email"], "role": "Owner"},
    )
    assert denied.status_code in {403, 409}

    members = client.get("/api/v1/memberships", headers=auth_header(owner_tokens, org["id"]))
    target_membership = next(item for item in members.json() if item["email"] == target["email"])
    promote = client.patch(
        f"/api/v1/memberships/{target_membership['id']}",
        headers=auth_header(admin_tokens, org["id"]),
        json={"role": "Owner"},
    )
    assert promote.status_code == 403

    viewer_tokens = login_user(client, target["email"], target["password"])
    self_promote = client.patch(
        f"/api/v1/memberships/{target_membership['id']}",
        headers=auth_header(viewer_tokens, org["id"]),
        json={"role": "Owner"},
    )
    assert self_promote.status_code == 403


def test_api_key_authentication_and_scope_enforcement(client: TestClient) -> None:
    owner = register_user(client, "key-owner@example.com")
    tokens = login_user(client, owner["email"], owner["password"])
    org = _create_org(client, tokens, "Key Org", "key-org")

    created = client.post(
        "/api/v1/api-keys",
        headers=auth_header(tokens, org["id"]),
        json={"name": "reader", "role": "Viewer", "scopes": ["organization.read"]},
    )
    assert created.status_code == 201, created.text
    secret = created.json()["secret"]
    assert secret

    allowed = client.get(
        f"/api/v1/organizations/{org['id']}",
        headers={"Authorization": f"Bearer {secret}", "X-Organization-Id": org["id"]},
    )
    assert allowed.status_code == 200, allowed.text

    denied_scope = client.get(
        "/api/v1/memberships",
        headers={"Authorization": f"Bearer {secret}", "X-Organization-Id": org["id"]},
    )
    assert denied_scope.status_code == 403

    other = register_user(client, "key-other@example.com")
    other_tokens = login_user(client, other["email"], other["password"])
    other_org = _create_org(client, other_tokens, "Other Key Org", "other-key-org")
    cross = client.get(
        f"/api/v1/organizations/{other_org['id']}",
        headers={"Authorization": f"Bearer {secret}", "X-Organization-Id": other_org["id"]},
    )
    assert cross.status_code == 404


def test_api_key_cannot_exceed_creator_permissions(client: TestClient) -> None:
    owner = register_user(client, "key-limit-owner@example.com")
    admin = register_user(client, "key-limit-admin@example.com")
    owner_tokens = login_user(client, owner["email"], owner["password"])
    org = _create_org(client, owner_tokens, "Key Limit Org", "key-limit-org")
    _add_member(client, owner_tokens, org["id"], admin["email"], "Administrator")
    admin_tokens = login_user(client, admin["email"], admin["password"])

    denied = client.post(
        "/api/v1/api-keys",
        headers=auth_header(admin_tokens, org["id"]),
        json={"name": "owner-key", "role": "Owner", "scopes": ["organization.read", "memberships.manage"]},
    )
    assert denied.status_code == 403


def test_service_account_key_permissions_and_disabled_status(client: TestClient, migrator_engine) -> None:
    owner = register_user(client, "sa-owner@example.com")
    tokens = login_user(client, owner["email"], owner["password"])
    org = _create_org(client, tokens, "Service Account Org", "sa-org")
    account = client.post(
        "/api/v1/service-accounts",
        headers=auth_header(tokens, org["id"]),
        json={"name": "ingest-bot", "role": "Operator"},
    )
    assert account.status_code == 201, account.text
    created = client.post(
        "/api/v1/api-keys",
        headers=auth_header(tokens, org["id"]),
        json={
            "name": "sa-key",
            "role": "Operator",
            "scopes": ["organization.read", "memberships.read", "workflows.execute"],
            "service_account_id": account.json()["id"],
        },
    )
    assert created.status_code == 201, created.text
    secret = created.json()["secret"]

    allowed = client.get(
        "/api/v1/memberships",
        headers={"Authorization": f"Bearer {secret}", "X-Organization-Id": org["id"]},
    )
    assert allowed.status_code == 200, allowed.text

    denied = client.post(
        "/api/v1/memberships",
        headers={"Authorization": f"Bearer {secret}", "X-Organization-Id": org["id"]},
        json={"email": owner["email"], "role": "Viewer"},
    )
    assert denied.status_code == 403

    with migrator_engine.begin() as connection:
        connection.execute(
            text("UPDATE service_accounts SET status = 'disabled' WHERE id = CAST(:id AS uuid)"),
            {"id": account.json()["id"]},
        )
    disabled = client.get(
        "/api/v1/memberships",
        headers={"Authorization": f"Bearer {secret}", "X-Organization-Id": org["id"]},
    )
    assert disabled.status_code == 401


def test_audit_redacts_secrets_and_omits_raw_tokens(client: TestClient) -> None:
    owner = register_user(client, "audit-owner@example.com")
    tokens = login_user(client, owner["email"], owner["password"])
    org = _create_org(client, tokens, "Audit Org", "audit-org")
    created = client.post(
        "/api/v1/api-keys",
        headers=auth_header(tokens, org["id"]),
        json={"name": "audit-key", "role": "Viewer", "scopes": ["organization.read"]},
    )
    secret = created.json()["secret"]
    audit = client.get("/api/v1/audit", headers=auth_header(tokens, org["id"]))
    assert audit.status_code == 200
    serialized = str(audit.json())
    assert secret not in serialized
    assert tokens["refresh_token"] not in serialized
    assert tokens["access_token"] not in serialized

    redacted = redact_metadata(
        {
            "password": "super-secret",
            "nested": {"refresh_token": "abc", "safe": "ok"},
            "api_key": "rfk_example",
        }
    )
    assert redacted["password"] == "[redacted]"
    assert redacted["nested"]["refresh_token"] == "[redacted]"
    assert redacted["nested"]["safe"] == "ok"
    assert redacted["api_key"] == "[redacted]"


def test_login_sets_httponly_refresh_cookie_and_csrf(client: TestClient) -> None:
    user = register_user(client, "cookie-user@example.com")
    response = client.post("/api/v1/auth/login", json={"email": user["email"], "password": user["password"]})
    assert response.status_code == 200
    refresh_cookie = response.cookies.get("rf_refresh")
    csrf_cookie = response.cookies.get("rf_csrf")
    assert refresh_cookie
    assert csrf_cookie
    set_cookie = ",".join(response.headers.get_list("set-cookie")).lower()
    assert "httponly" in set_cookie
    assert "rf_refresh=" in set_cookie

    missing_csrf = client.post("/api/v1/auth/refresh", json={})
    assert missing_csrf.status_code == 403

    refreshed = client.post("/api/v1/auth/refresh", json={}, headers={"X-CSRF-Token": csrf_cookie})
    assert refreshed.status_code == 200, refreshed.text
    assert refreshed.json()["access_token"]
    assert refreshed.cookies.get("rf_refresh") != refresh_cookie


def test_refresh_cookie_reuse_revokes_family(client: TestClient) -> None:
    user = register_user(client, "cookie-reuse@example.com")
    login = client.post("/api/v1/auth/login", json={"email": user["email"], "password": user["password"]})
    original_refresh = login.cookies.get("rf_refresh")
    csrf = login.cookies.get("rf_csrf")
    rotated = client.post("/api/v1/auth/refresh", json={}, headers={"X-CSRF-Token": csrf})
    assert rotated.status_code == 200
    new_csrf = rotated.cookies.get("rf_csrf") or csrf

    client.cookies.set("rf_refresh", original_refresh)
    reuse = client.post("/api/v1/auth/refresh", json={}, headers={"X-CSRF-Token": new_csrf})
    assert reuse.status_code == 401

    latest = rotated.cookies.get("rf_refresh")
    client.cookies.set("rf_refresh", latest)
    family_blocked = client.post("/api/v1/auth/refresh", json={}, headers={"X-CSRF-Token": new_csrf})
    assert family_blocked.status_code == 401


def test_json_refresh_still_rotates_for_api_clients(client: TestClient) -> None:
    user = register_user(client, f"json-refresh-{uuid4().hex[:8]}@example.com")
    tokens = login_user(client, user["email"], user["password"])
    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refreshed.status_code == 200
    assert refreshed.json()["refresh_token"] != tokens["refresh_token"]
