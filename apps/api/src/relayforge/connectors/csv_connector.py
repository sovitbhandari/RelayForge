from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Any
from uuid import UUID

from relayforge.config import get_settings
from relayforge.connectors.base import BaseConnector
from relayforge.connectors.errors import VALIDATION, ConnectorError
from relayforge.connectors.mapping import apply_mapping
from relayforge.connectors.types import ConnectionTestResult, ConnectorContext, ConnectorDefinition, ReadResult

CSV_DEFINITION = ConnectorDefinition(
    connector_type="csv",
    display_name="CSV import",
    description="Secure CSV upload, preview, validation, and partial-success import.",
    version="1.0.0",
    capabilities=("test_connection", "discover_resources", "read", "incremental_sync", "health_check"),
    config_schema={
        "type": "object",
        "properties": {
            "delimiter": {"type": "string"},
            "encoding": {"type": "string"},
            "id_column": {"type": "string"},
            "mapping": {"type": "object"},
        },
    },
    auth_requirements={"types": ["none"]},
    operations=("upload", "preview", "import", "read"),
    action_risk={},
)

MAX_BYTES = 1_000_000
ALLOWED_ENCODINGS = ("utf-8-sig", "utf-8", "latin-1")


class CsvConnector(BaseConnector):
    definition = CSV_DEFINITION

    def validate_config(self, config: dict[str, Any]) -> dict[str, Any]:
        delimiter = str(config.get("delimiter") or ",")
        if len(delimiter) != 1:
            raise ConnectorError(VALIDATION, "CSV delimiter must be a single character.")
        return {
            **config,
            "delimiter": delimiter,
            "encoding": str(config.get("encoding") or "auto"),
            "id_column": str(config.get("id_column") or "id"),
        }

    def test_connection(self, context: ConnectorContext) -> ConnectionTestResult:
        path = _storage_path(context)
        exists = path.exists()
        return ConnectionTestResult(
            ok=exists,
            status="connected" if exists else "configured",
            detail={"uploaded": exists, "partial_success": True},
            verified_live=False,
        )

    def discover_resources(self, context: ConnectorContext) -> list[dict[str, Any]]:
        preview = preview_csv(context)
        return [{"name": "rows", "kind": "csv", "headers": preview["headers"]}]

    def read(
        self,
        context: ConnectorContext,
        resource: str,
        *,
        cursor: str | None = None,
        query: dict[str, Any] | None = None,
    ) -> ReadResult:
        parsed = parse_csv_file(_storage_path(context), context.config)
        start = int(cursor or 0)
        limit = int((query or {}).get("limit") or 100)
        records = parsed["rows"][start : start + limit]
        next_cursor = str(start + limit) if start + limit < len(parsed["rows"]) else None
        return ReadResult(records=records, next_cursor=next_cursor, raw_count=len(records))


def _storage_path(context: ConnectorContext) -> Path:
    settings = get_settings()
    root = Path(settings.csv_upload_dir)
    return root / context.organization_id / f"{context.integration_id}.csv"


def store_upload(organization_id: UUID, integration_id: UUID, payload: bytes) -> Path:
    if len(payload) > MAX_BYTES:
        raise ConnectorError(VALIDATION, "CSV uploads must be 1 MB or smaller.")
    if b"\x00" in payload:
        raise ConnectorError(VALIDATION, "CSV uploads must not contain binary null bytes.")
    settings = get_settings()
    directory = Path(settings.csv_upload_dir) / str(organization_id)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{integration_id}.csv"
    path.write_bytes(payload)
    return path


def detect_encoding(payload: bytes, requested: str) -> str:
    if requested != "auto":
        return requested
    for encoding in ALLOWED_ENCODINGS:
        try:
            payload.decode(encoding)
            return encoding
        except UnicodeDecodeError:
            continue
    raise ConnectorError(VALIDATION, "CSV encoding could not be detected.")


def parse_csv_file(path: Path, config: dict[str, Any]) -> dict[str, Any]:
    if not path.exists():
        raise ConnectorError(VALIDATION, "No CSV file has been uploaded for this integration.")
    payload = path.read_bytes()
    encoding = detect_encoding(payload, str(config.get("encoding") or "auto"))
    text = payload.decode(encoding)
    reader = csv.DictReader(io.StringIO(text), delimiter=str(config.get("delimiter") or ","))
    if not reader.fieldnames:
        raise ConnectorError(VALIDATION, "CSV header row is missing.")
    headers = [name.strip() for name in reader.fieldnames if name]
    rows = []
    for index, row in enumerate(reader, start=1):
        cleaned = {str(key).strip(): (value.strip() if isinstance(value, str) else value) for key, value in row.items()}
        cleaned["_row_number"] = index
        rows.append(cleaned)
    return {"encoding": encoding, "headers": headers, "rows": rows}


def preview_csv(context: ConnectorContext, mapping: dict[str, Any] | None = None) -> dict[str, Any]:
    parsed = parse_csv_file(_storage_path(context), context.config)
    mapping = mapping or context.config.get("mapping") or {}
    preview_rows = []
    errors = []
    seen: set[str] = set()
    duplicates = 0
    unexpected = []
    expected = set((mapping.get("fields") or {}).keys()) if mapping else set()
    if expected:
        unexpected = [header for header in parsed["headers"] if header not in expected]
    for row in parsed["rows"][:20]:
        if mapping:
            result = apply_mapping(
                row,
                mapping,
                source_system="csv",
                source_id_field=str(context.config.get("id_column") or "id"),
            )
            preview_rows.append(result)
            if not result["valid"]:
                errors.extend(result["errors"])
            source_id = result["source_id"]
        else:
            preview_rows.append(row)
            source_id = str(row.get(context.config.get("id_column") or "id") or "")
        if source_id:
            if source_id in seen:
                duplicates += 1
            seen.add(str(source_id))
    return {
        "encoding": parsed["encoding"],
        "headers": parsed["headers"],
        "row_count": len(parsed["rows"]),
        "preview": preview_rows,
        "errors": errors,
        "duplicates": duplicates,
        "unexpected_columns": unexpected,
        "partial_success": True,
        "atomic": False,
    }
