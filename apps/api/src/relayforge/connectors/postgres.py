from __future__ import annotations

from typing import Any

import psycopg
from psycopg.rows import dict_row

from relayforge.connectors.base import BaseConnector
from relayforge.connectors.errors import AUTHENTICATION, TEMPORARY, VALIDATION, ConnectorError
from relayforge.connectors.ssrf import validate_host
from relayforge.connectors.types import ConnectionTestResult, ConnectorContext, ConnectorDefinition, ReadResult

POSTGRES_DEFINITION = ConnectorDefinition(
    connector_type="postgresql",
    display_name="PostgreSQL",
    description="Read-only access to approved external PostgreSQL sources through allowlisted queries.",
    version="1.0.0",
    capabilities=("authenticate", "test_connection", "discover_resources", "read", "incremental_sync", "health_check"),
    config_schema={
        "type": "object",
        "required": ["host", "database"],
        "properties": {
            "host": {"type": "string"},
            "port": {"type": "integer"},
            "database": {"type": "string"},
            "sslmode": {"type": "string"},
            "connect_timeout_seconds": {"type": "integer"},
            "query_timeout_ms": {"type": "integer"},
            "queries": {"type": "object"},
        },
    },
    auth_requirements={"types": ["password"], "fields": ["username", "password"]},
    operations=("test_connection", "discover_resources", "read", "health_check"),
    action_risk={},
)

FORBIDDEN_SQL = ("insert ", "update ", "delete ", "drop ", "alter ", "truncate ", "create ", "grant ", "revoke ", ";")


class PostgresConnector(BaseConnector):
    definition = POSTGRES_DEFINITION

    def validate_config(self, config: dict[str, Any]) -> dict[str, Any]:
        host = str(config.get("host") or "")
        database = str(config.get("database") or "")
        if not host or not database:
            raise ConnectorError(VALIDATION, "PostgreSQL connectors require host and database.")
        validate_host(host, int(config.get("port") or 5432))
        queries = config.get("queries") or {}
        if not isinstance(queries, dict):
            raise ConnectorError(VALIDATION, "PostgreSQL queries must be an allowlisted object.")
        cleaned: dict[str, str] = {}
        for name, sql in queries.items():
            cleaned[str(name)] = _validate_sql(str(sql))
        return {
            **config,
            "host": host,
            "port": int(config.get("port") or 5432),
            "database": database,
            "sslmode": str(config.get("sslmode") or "prefer"),
            "connect_timeout_seconds": int(config.get("connect_timeout_seconds") or 5),
            "query_timeout_ms": int(config.get("query_timeout_ms") or 5000),
            "queries": cleaned,
        }

    def _connect(self, context: ConnectorContext) -> psycopg.Connection[Any]:
        try:
            conn = psycopg.connect(
                host=context.config["host"],
                port=int(context.config["port"]),
                dbname=context.config["database"],
                user=context.credentials.get("username", ""),
                password=context.credentials.get("password", ""),
                sslmode=context.config.get("sslmode") or "prefer",
                connect_timeout=int(context.config.get("connect_timeout_seconds") or 5),
                row_factory=dict_row,
            )
        except psycopg.OperationalError as exc:
            message = str(exc).lower()
            if "password" in message or "authentication" in message:
                raise ConnectorError(AUTHENTICATION, "PostgreSQL authentication failed.") from exc
            raise ConnectorError(TEMPORARY, "PostgreSQL connection failed.", retryable=True) from exc
        timeout_ms = int(context.config.get("query_timeout_ms") or 5000)
        conn.execute("SET default_transaction_read_only = on")
        conn.execute("SELECT set_config('statement_timeout', %s, true)", (str(timeout_ms),))
        return conn

    def test_connection(self, context: ConnectorContext) -> ConnectionTestResult:
        with self._connect(context) as conn:
            row = conn.execute("SELECT current_user AS username, current_database() AS database").fetchone()
            readonly = conn.execute("SHOW default_transaction_read_only").fetchone()
        detail = dict(row or {})
        detail["read_only"] = (readonly or {}).get("default_transaction_read_only") == "on"
        return ConnectionTestResult(ok=True, status="connected", detail=detail, verified_live=False)

    def discover_resources(self, context: ConnectorContext) -> list[dict[str, Any]]:
        sql = """
            SELECT table_schema, table_name, table_type
            FROM information_schema.tables
            WHERE table_schema NOT IN ('pg_catalog', 'information_schema')
            ORDER BY table_schema, table_name
        """
        with self._connect(context) as conn:
            tables = list(conn.execute(sql).fetchall())
            resources = []
            for table in tables:
                columns = list(
                    conn.execute(
                        """
                        SELECT column_name, data_type, is_nullable
                        FROM information_schema.columns
                        WHERE table_schema = %s AND table_name = %s
                        ORDER BY ordinal_position
                        """,
                        (table["table_schema"], table["table_name"]),
                    ).fetchall()
                )
                resources.append(
                    {
                        "schema": table["table_schema"],
                        "name": table["table_name"],
                        "kind": table["table_type"],
                        "columns": columns,
                    }
                )
        return resources

    def read(
        self,
        context: ConnectorContext,
        resource: str,
        *,
        cursor: str | None = None,
        query: dict[str, Any] | None = None,
    ) -> ReadResult:
        queries = context.config.get("queries") or {}
        sql = queries.get(resource)
        if not sql:
            raise ConnectorError(VALIDATION, "The requested PostgreSQL query is not allowlisted.")
        params = dict(query or {})
        params.setdefault("cursor", cursor)
        params.setdefault("limit", 100)
        with self._connect(context) as conn:
            rows = list(conn.execute(sql, params).fetchall())
        records = [dict(row) for row in rows]
        next_cursor = None
        if records:
            last = records[-1]
            next_cursor = str(last.get("cursor") or last.get("updated_at") or last.get("id") or "")
            if len(records) < int(params["limit"]):
                next_cursor = None
        return ReadResult(records=records, next_cursor=next_cursor, raw_count=len(records))


def _validate_sql(sql: str) -> str:
    stripped = sql.strip().rstrip(";")
    lowered = f"{stripped.lower()} "
    if not lowered.startswith("select "):
        raise ConnectorError(VALIDATION, "Only allowlisted SELECT queries are permitted.")
    if any(token in lowered for token in FORBIDDEN_SQL):
        raise ConnectorError(VALIDATION, "PostgreSQL queries must be single read-only SELECT statements.")
    return stripped
