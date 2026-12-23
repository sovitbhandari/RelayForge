from fastapi.testclient import TestClient
from sqlalchemy import text

from tests.conftest import auth_header, login_user, register_user


def _create_org(client: TestClient, tokens: dict, name: str, slug: str) -> dict:
    response = client.post(
        "/api/v1/organizations",
        headers=auth_header(tokens),
        json={"name": name, "slug": slug},
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_two_organizations_and_cross_tenant_block(client: TestClient) -> None:
    alice = register_user(client, "alice-tenant@example.com")
    bob = register_user(client, "bob-tenant@example.com")
    alice_tokens = login_user(client, alice["email"], alice["password"])
    bob_tokens = login_user(client, bob["email"], bob["password"])

    org_a = _create_org(client, alice_tokens, "Northstar Software", "northstar-software")
    org_b = _create_org(client, bob_tokens, "Meridian Logistics", "meridian-logistics")

    alice_orgs = client.get("/api/v1/organizations", headers=auth_header(alice_tokens))
    assert alice_orgs.status_code == 200
    assert {item["slug"] for item in alice_orgs.json()} == {"northstar-software"}

    bob_members = client.get("/api/v1/memberships", headers=auth_header(bob_tokens, org_a["id"]))
    assert bob_members.status_code == 404

    alice_on_b = client.get(
        f"/api/v1/organizations/{org_b['id']}",
        headers=auth_header(alice_tokens, org_b["id"]),
    )
    assert alice_on_b.status_code == 404

    alice_audit_on_b = client.get("/api/v1/audit", headers=auth_header(alice_tokens, org_b["id"]))
    assert alice_audit_on_b.status_code == 404

    bob_keys_on_a = client.get("/api/v1/api-keys", headers=auth_header(bob_tokens, org_a["id"]))
    assert bob_keys_on_a.status_code == 404


def test_organization_switch_for_shared_user(client: TestClient) -> None:
    owner_a = register_user(client, "owner-a@example.com")
    owner_b = register_user(client, "owner-b@example.com")
    shared = register_user(client, "shared@example.com")
    tokens_a = login_user(client, owner_a["email"], owner_a["password"])
    tokens_b = login_user(client, owner_b["email"], owner_b["password"])
    shared_tokens = login_user(client, shared["email"], shared["password"])

    org_a = _create_org(client, tokens_a, "Org A", "org-a")
    org_b = _create_org(client, tokens_b, "Org B", "org-b")

    add_a = client.post(
        "/api/v1/memberships",
        headers=auth_header(tokens_a, org_a["id"]),
        json={"email": shared["email"], "role": "Operator"},
    )
    add_b = client.post(
        "/api/v1/memberships",
        headers=auth_header(tokens_b, org_b["id"]),
        json={"email": shared["email"], "role": "Viewer"},
    )
    assert add_a.status_code == 201, add_a.text
    assert add_b.status_code == 201, add_b.text

    listed = client.get("/api/v1/organizations", headers=auth_header(shared_tokens))
    assert {item["slug"] for item in listed.json()} == {"org-a", "org-b"}

    members_a = client.get("/api/v1/memberships", headers=auth_header(shared_tokens, org_a["id"]))
    members_b = client.get("/api/v1/memberships", headers=auth_header(shared_tokens, org_b["id"]))
    assert members_a.status_code == 200
    assert members_b.status_code == 200
    emails_a = {item["email"] for item in members_a.json()}
    emails_b = {item["email"] for item in members_b.json()}
    assert "owner-b@example.com" not in emails_a
    assert "owner-a@example.com" not in emails_b


def test_rls_hides_other_tenant_rows_for_app_role(client: TestClient, app_session) -> None:
    alice = register_user(client, "rls-alice@example.com")
    bob = register_user(client, "rls-bob@example.com")
    alice_tokens = login_user(client, alice["email"], alice["password"])
    bob_tokens = login_user(client, bob["email"], bob["password"])
    org_a = _create_org(client, alice_tokens, "RLS A", "rls-a")
    org_b = _create_org(client, bob_tokens, "RLS B", "rls-b")

    app_session.begin()
    app_session.execute(text("SELECT set_config('app.current_user_id', :value, true)"), {"value": ""})
    app_session.execute(
        text("SELECT set_config('app.current_organization_id', :value, true)"),
        {"value": org_a["id"]},
    )
    visible = app_session.execute(text("SELECT slug FROM organizations ORDER BY slug")).scalars().all()
    memberships = app_session.execute(text("SELECT organization_id::text FROM memberships")).scalars().all()
    app_session.rollback()

    assert visible == ["rls-a"]
    assert memberships == [org_a["id"]]
    assert org_b["id"] not in memberships


def test_viewer_cannot_manage_members(client: TestClient) -> None:
    owner = register_user(client, "owner-rbac@example.com")
    viewer = register_user(client, "viewer-rbac@example.com")
    owner_tokens = login_user(client, owner["email"], owner["password"])
    viewer_tokens = login_user(client, viewer["email"], viewer["password"])
    org = _create_org(client, owner_tokens, "RBAC Org", "rbac-org")
    added = client.post(
        "/api/v1/memberships",
        headers=auth_header(owner_tokens, org["id"]),
        json={"email": viewer["email"], "role": "Viewer"},
    )
    assert added.status_code == 201
    denied = client.post(
        "/api/v1/memberships",
        headers=auth_header(viewer_tokens, org["id"]),
        json={"email": owner["email"], "role": "Viewer"},
    )
    assert denied.status_code == 403
    audit_denied = client.get("/api/v1/audit", headers=auth_header(viewer_tokens, org["id"]))
    assert audit_denied.status_code == 403
