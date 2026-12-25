from __future__ import annotations

from typing import Any

from relayforge.connectors.errors import VALIDATION, ConnectorError

ALLOWED_TRANSFORMS = {"string", "integer", "number", "boolean", "datetime"}


def validate_mapping(mapping: dict[str, Any]) -> dict[str, Any]:
    fields = mapping.get("fields")
    if not isinstance(fields, dict) or not fields:
        raise ConnectorError(VALIDATION, "A mapping must include a non-empty fields object.")
    required = mapping.get("required") or []
    if not isinstance(required, list):
        raise ConnectorError(VALIDATION, "Mapping required fields must be a list.")
    for source, spec in fields.items():
        if not isinstance(source, str) or not source:
            raise ConnectorError(VALIDATION, "Mapping source fields must be strings.")
        if isinstance(spec, str):
            continue
        if not isinstance(spec, dict) or "target" not in spec:
            raise ConnectorError(VALIDATION, "Each mapping field must be a target name or an object with target.")
        transform = spec.get("transform", "string")
        if transform not in ALLOWED_TRANSFORMS:
            raise ConnectorError(VALIDATION, f"Unsupported mapping transform '{transform}'.")
    return mapping


def _coerce(value: Any, transform: str) -> Any:
    if value is None or value == "":
        return None
    if transform == "string":
        return str(value)
    if transform == "integer":
        return int(value)
    if transform == "number":
        return float(value)
    if transform == "boolean":
        if isinstance(value, bool):
            return value
        lowered = str(value).strip().lower()
        if lowered in {"true", "1", "yes"}:
            return True
        if lowered in {"false", "0", "no"}:
            return False
        raise ValueError("invalid boolean")
    if transform == "datetime":
        return str(value)
    raise ValueError("unsupported transform")


def apply_mapping(
    record: dict[str, Any],
    mapping: dict[str, Any],
    *,
    source_system: str,
    source_id_field: str,
) -> dict[str, Any]:
    validated = validate_mapping(mapping)
    normalized: dict[str, Any] = {}
    errors: list[dict[str, str]] = []
    for source, spec in validated["fields"].items():
        target = spec if isinstance(spec, str) else str(spec["target"])
        transform = "string" if isinstance(spec, str) else str(spec.get("transform", "string"))
        try:
            normalized[target] = _coerce(record.get(source), transform)
        except (TypeError, ValueError):
            errors.append({"field": source, "error": f"Unable to coerce {source} as {transform}."})
    missing = [field for field in validated.get("required", []) if not normalized.get(field)]
    for field in missing:
        errors.append({"field": field, "error": "Required field is missing."})
    source_id = record.get(source_id_field)
    if source_id is None:
        errors.append({"field": source_id_field, "error": "Source identifier is missing."})
    return {
        "source_system": source_system,
        "source_id": None if source_id is None else str(source_id),
        "normalized": normalized,
        "errors": errors,
        "valid": not errors,
        "provenance": {
            "source_system": source_system,
            "source_id": None if source_id is None else str(source_id),
            "original": record,
        },
    }


NORTHSTAR_TICKET_MAPPING = {
    "domain": "support_ticket",
    "source_id_field": "id",
    "required": ["ticket_id", "subject"],
    "fields": {
        "id": "ticket_id",
        "customer_id": "customer_id",
        "subject": "subject",
        "body": "body",
        "status": "status",
        "priority": "priority",
    },
}

NORTHSTAR_CUSTOMER_MAPPING = {
    "domain": "customer",
    "source_id_field": "id",
    "required": ["customer_id", "name"],
    "fields": {
        "id": "customer_id",
        "name": "name",
        "plan": "plan",
        "status": "status",
        "contact_email": "contact_email",
    },
}

INCIDENT_MAPPING = {
    "domain": "incident",
    "source_id_field": "id",
    "required": ["incident_id", "title"],
    "fields": {
        "id": "incident_id",
        "title": "title",
        "severity": "severity",
        "status": "status",
    },
}

SHIPMENT_MAPPING = {
    "domain": "shipment",
    "source_id_field": "shipment_id",
    "required": ["shipment_id", "status"],
    "fields": {
        "shipment_id": "shipment_id",
        "tracking_number": "tracking_number",
        "status": "status",
        "delay_hours": {"target": "delay_hours", "transform": "integer"},
    },
}
