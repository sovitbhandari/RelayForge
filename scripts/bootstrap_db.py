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

    _ensure_customer_ops(
        host=host,
        port=port,
        admin_user=admin_user,
        admin_password=admin_password,
    )
    print("Database bootstrap completed.")


def _ensure_customer_ops(*, host: str, port: str, admin_user: str, admin_password: str) -> None:
    reader = env("CUSTOMER_PG_USER", "customer_reader")
    reader_password = env("CUSTOMER_PG_PASSWORD", "dev-only-customer-reader-password")
    database = env("CUSTOMER_PG_DATABASE", "customer_ops")
    admin_dsn = f"postgresql://{admin_user}:{admin_password}@{host}:{port}/postgres"
    with psycopg.connect(admin_dsn, autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (reader,))
            if cur.fetchone() is None:
                cur.execute(
                    sql.SQL("CREATE ROLE {} LOGIN PASSWORD {} NOSUPERUSER NOBYPASSRLS").format(
                        sql.Identifier(reader),
                        sql.Literal(reader_password),
                    )
                )
            else:
                cur.execute(
                    sql.SQL("ALTER ROLE {} LOGIN PASSWORD {}").format(
                        sql.Identifier(reader),
                        sql.Literal(reader_password),
                    )
                )
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (database,))
            if cur.fetchone() is None:
                cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(database)))
            cur.execute(sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(sql.Identifier(database), sql.Identifier(reader)))
    customer_dsn = f"postgresql://{admin_user}:{admin_password}@{host}:{port}/{database}"
    with psycopg.connect(customer_dsn, autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS shipments (
                  id serial PRIMARY KEY,
                  shipment_id text UNIQUE NOT NULL,
                  tracking_number text NOT NULL,
                  status text NOT NULL,
                  delay_hours integer NOT NULL DEFAULT 0,
                  updated_at timestamptz NOT NULL DEFAULT now()
                )
                """
            )
            cur.execute(
                """
                INSERT INTO shipments (shipment_id, tracking_number, status, delay_hours)
                VALUES
                  ('SH-100', 'TRK-100', 'delayed', 30),
                  ('SH-101', 'TRK-101', 'in_transit', 0)
                ON CONFLICT (shipment_id) DO NOTHING
                """
            )
            cur.execute("REVOKE ALL ON TABLE shipments FROM PUBLIC")
            cur.execute(sql.SQL("GRANT SELECT ON TABLE shipments TO {}").format(sql.Identifier(reader)))
            cur.execute(sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(sql.Identifier(reader)))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # pragma: no cover
        print(f"Bootstrap failed: {exc}", file=sys.stderr)
        raise
