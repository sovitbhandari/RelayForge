import os
from collections.abc import Generator
from urllib.parse import urlparse, urlunparse
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

os.environ.setdefault("RELAYFORGE_ENV", "development")
os.environ.setdefault("SEED_DEMO_DATA", "false")
# Isolate pytest from the Compose worker, which polls relayforge-support.
os.environ["TEMPORAL_TASK_QUEUE"] = "relayforge-support-test"


def _replace_database(url: str, database: str) -> str:
    parsed = urlparse(url)
    return urlunparse(parsed._replace(path=f"/{database}"))


def _ensure_test_database() -> None:
    source_url = os.environ.get("MIGRATION_DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not source_url:
        return
    parsed = urlparse(source_url)
    current_db = parsed.path.lstrip("/")
    if current_db.endswith("_test"):
        return
    test_db = f"{current_db}_test"
    admin_user = os.environ.get("POSTGRES_SUPERUSER", "relayforge_admin")
    admin_password = os.environ.get("POSTGRES_SUPERUSER_PASSWORD", "dev-only-admin-password")
    host = parsed.hostname or "localhost"
    port = parsed.port or 5432
    admin_engine = create_engine(
        f"postgresql+psycopg://{admin_user}:{admin_password}@{host}:{port}/postgres",
        isolation_level="AUTOCOMMIT",
    )
    with admin_engine.connect() as connection:
        exists = connection.execute(text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": test_db}).scalar()
        if not exists:
            connection.execute(text(f'CREATE DATABASE "{test_db}" OWNER relayforge_migrator'))
        connection.execute(text(f'GRANT CONNECT ON DATABASE "{test_db}" TO relayforge_app'))
        connection.execute(text(f'GRANT CONNECT ON DATABASE "{test_db}" TO relayforge_migrator'))
    admin_engine.dispose()
    test_admin = create_engine(
        f"postgresql+psycopg://{admin_user}:{admin_password}@{host}:{port}/{test_db}",
        isolation_level="AUTOCOMMIT",
    )
    with test_admin.connect() as connection:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS pgcrypto"))
        connection.execute(text("REVOKE CREATE ON SCHEMA public FROM PUBLIC"))
        connection.execute(text("GRANT USAGE, CREATE ON SCHEMA public TO relayforge_migrator"))
        connection.execute(text("GRANT USAGE ON SCHEMA public TO relayforge_app"))
        connection.execute(text("ALTER SCHEMA public OWNER TO relayforge_migrator"))
        connection.execute(text(f'ALTER DATABASE "{test_db}" OWNER TO relayforge_migrator'))
    test_admin.dispose()
    current_app_url = os.environ.get("DATABASE_URL") or source_url
    os.environ["DATABASE_URL"] = _replace_database(current_app_url, test_db)
    if os.environ.get("MIGRATION_DATABASE_URL"):
        os.environ["MIGRATION_DATABASE_URL"] = _replace_database(os.environ["MIGRATION_DATABASE_URL"], test_db)
    else:
        os.environ["MIGRATION_DATABASE_URL"] = _replace_database(source_url, test_db)


_ensure_test_database()

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402

from relayforge.config import get_settings  # noqa: E402
from relayforge.main import app  # noqa: E402

get_settings.cache_clear()
settings = get_settings()

alembic_config = Config("alembic.ini")
alembic_config.set_main_option("sqlalchemy.url", settings.migration_database_url.replace("%", "%%"))
command.upgrade(alembic_config, "head")


@pytest.fixture(scope="session")
def migrator_engine():
    engine = create_engine(settings.migration_database_url, pool_pre_ping=True)
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def app_engine():
    engine = create_engine(settings.database_url, pool_pre_ping=True)
    yield engine
    engine.dispose()


@pytest.fixture(autouse=True)
def clean_database(migrator_engine) -> Generator[None, None, None]:
    with migrator_engine.begin() as connection:
        connection.execute(
            text(
                """
                TRUNCATE TABLE
                  connector_metrics,
                  normalized_records,
                  sync_checkpoints,
                  sync_jobs,
                  field_mappings,
                  integrations,
                  credential_references,
                  action_executions,
                  approval_requests,
                  step_executions,
                  workflow_executions,
                  workflow_versions,
                  workflow_definitions,
                  outbox_messages,
                  events,
                  documents,
                  audit_records,
                  api_keys,
                  service_accounts,
                  refresh_tokens,
                  memberships,
                  organizations,
                  users
                RESTART IDENTITY CASCADE
                """
            )
        )
    yield


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def app_session(app_engine) -> Generator[Session, None, None]:
    session_factory = sessionmaker(bind=app_engine, autoflush=False, autocommit=False)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()


def register_user(client: TestClient, email: str | None = None, password: str = "CorrectHorseBattery1") -> dict:
    payload = {
        "email": email or f"user-{uuid4().hex[:10]}@example.com",
        "password": password,
        "display_name": "Test User",
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201, response.text
    return payload


def login_user(client: TestClient, email: str, password: str = "CorrectHorseBattery1") -> dict:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return response.json()


def auth_header(tokens: dict, organization_id: str | None = None) -> dict[str, str]:
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    if organization_id:
        headers["X-Organization-Id"] = organization_id
    return headers
