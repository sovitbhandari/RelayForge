"""Create database roles and the RelayForge database using a local superuser."""

from __future__ import annotations

import os
import sys

import psycopg
from psycopg import sql


def env(name: str, default: str) -> str:
    return os.environ.get(name, default)


def main() -> None:
    host = env("POSTGRES_HOST", "localhost")
    port = env("POSTGRES_PORT", "5433")
    admin_user = env("POSTGRES_SUPERUSER", "relayforge_admin")
    admin_password = env("POSTGRES_SUPERUSER_PASSWORD", "dev-only-admin-password")
    database = env("POSTGRES_DB", "relayforge")
    migrator_user = env("POSTGRES_MIGRATOR_USER", "relayforge_migrator")
    migrator_password = env("POSTGRES_MIGRATOR_PASSWORD", "dev-only-migrator-password")
    app_user = env("POSTGRES_APP_USER", "relayforge_app")
    app_password = env("POSTGRES_APP_PASSWORD", "dev-only-app-password")

    admin_dsn = f"postgresql://{admin_user}:{admin_password}@{host}:{port}/postgres"
    try:
        conn = psycopg.connect(admin_dsn, autocommit=True)
    except psycopg.Error:
        fallback = f"postgresql://{admin_user}:{admin_password}@{host}:{port}/{database}"
        conn = psycopg.connect(fallback, autocommit=True)

    with conn:
        with conn.cursor() as cur:
            for role, password, bypass in (
                (migrator_user, migrator_password, True),
                (app_user, app_password, False),
            ):
                cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (role,))
                if cur.fetchone() is None:
                    cur.execute(
                        sql.SQL("CREATE ROLE {} LOGIN PASSWORD {} {}").format(
                            sql.Identifier(role),
                            sql.Literal(password),
                            sql.SQL("BYPASSRLS" if bypass else "NOBYPASSRLS"),
                        )
                    )
                else:
                    cur.execute(
                        sql.SQL("ALTER ROLE {} LOGIN PASSWORD {} {}").format(
                            sql.Identifier(role),
                            sql.Literal(password),
                            sql.SQL("BYPASSRLS" if bypass else "NOBYPASSRLS"),
                        )
                    )

            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (database,))
            if cur.fetchone() is None:
                cur.execute(
                    sql.SQL("CREATE DATABASE {} OWNER {}").format(
                        sql.Identifier(database),
                        sql.Identifier(migrator_user),
                    )
                )

    db_dsn = f"postgresql://{admin_user}:{admin_password}@{host}:{port}/{database}"
    with psycopg.connect(db_dsn, autocommit=True) as db_conn:
        with db_conn.cursor() as cur:
            cur.execute("CREATE EXTENSION IF NOT EXISTS vector")
            cur.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")
            cur.execute(sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(sql.Identifier(database), sql.Identifier(app_user)))
            cur.execute(sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(sql.Identifier(database), sql.Identifier(migrator_user)))
            cur.execute("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
            cur.execute(sql.SQL("GRANT USAGE, CREATE ON SCHEMA public TO {}").format(sql.Identifier(migrator_user)))
            cur.execute(sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(sql.Identifier(app_user)))
            cur.execute(sql.SQL("ALTER SCHEMA public OWNER TO {}").format(sql.Identifier(migrator_user)))

    print("Database bootstrap completed.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # pragma: no cover
        print(f"Bootstrap failed: {exc}", file=sys.stderr)
        raise
