from fastapi.testclient import TestClient

from tests.conftest import login_user, register_user


def test_register_login_and_me(client: TestClient) -> None:
    user = register_user(client, "alice@example.com")
    tokens = login_user(client, user["email"], user["password"])
    assert tokens["token_type"] == "bearer"
    assert tokens["expires_in"] == 900
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert me.status_code == 200
    assert me.json()["email"] == "alice@example.com"


def test_login_rejects_invalid_password_without_revealing_account(client: TestClient) -> None:
    register_user(client, "bob@example.com")
    missing = client.post("/api/v1/auth/login", json={"email": "nobody@example.com", "password": "whatever-password"})
    wrong = client.post("/api/v1/auth/login", json={"email": "bob@example.com", "password": "wrong-password-1"})
    assert missing.status_code == 401
    assert wrong.status_code == 401
    assert missing.json()["error"]["message"] == wrong.json()["error"]["message"]


def test_refresh_rotates_and_reuse_revokes_family(client: TestClient) -> None:
    user = register_user(client, "carol@example.com")
    tokens = login_user(client, user["email"], user["password"])
    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refreshed.status_code == 200
    new_tokens = refreshed.json()
    assert new_tokens["refresh_token"] != tokens["refresh_token"]

    reuse = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert reuse.status_code == 401

    family_blocked = client.post("/api/v1/auth/refresh", json={"refresh_token": new_tokens["refresh_token"]})
    assert family_blocked.status_code == 401


def test_logout_revokes_refresh_token(client: TestClient) -> None:
    user = register_user(client, "dana@example.com")
    tokens = login_user(client, user["email"], user["password"])
    logout = client.post("/api/v1/auth/logout", json={"refresh_token": tokens["refresh_token"]})
    assert logout.status_code == 204
    refresh = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refresh.status_code == 401
