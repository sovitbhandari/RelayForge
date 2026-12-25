from __future__ import annotations

from relayforge.connectors.base import BaseConnector
from relayforge.connectors.csv_connector import CsvConnector
from relayforge.connectors.errors import VALIDATION, ConnectorError
from relayforge.connectors.github import GitHubConnector
from relayforge.connectors.northstar import NorthstarSupportConnector
from relayforge.connectors.postgres import PostgresConnector
from relayforge.connectors.rest import RestConnector
from relayforge.connectors.slack import SlackConnector
from relayforge.connectors.types import ConnectorDefinition

_CONNECTORS: dict[str, BaseConnector] = {
    "rest": RestConnector(),
    "postgresql": PostgresConnector(),
    "csv": CsvConnector(),
    "slack": SlackConnector(),
    "github": GitHubConnector(),
    "northstar_support": NorthstarSupportConnector(),
}


def list_definitions() -> list[ConnectorDefinition]:
    return [connector.definition for connector in _CONNECTORS.values()]


def get_connector(connector_type: str) -> BaseConnector:
    connector = _CONNECTORS.get(connector_type)
    if connector is None:
        raise ConnectorError(VALIDATION, f"Unknown connector type '{connector_type}'.")
    return connector


def definition_payload(definition: ConnectorDefinition) -> dict[str, object]:
    return {
        "connector_type": definition.connector_type,
        "display_name": definition.display_name,
        "description": definition.description,
        "version": definition.version,
        "capabilities": list(definition.capabilities),
        "config_schema": definition.config_schema,
        "auth_requirements": definition.auth_requirements,
        "operations": list(definition.operations),
        "action_risk": definition.action_risk,
        "simulated": definition.simulated,
    }
