from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from relayforge.config import get_settings
from relayforge.connectors.mapping import NORTHSTAR_CUSTOMER_MAPPING, NORTHSTAR_TICKET_MAPPING
from relayforge.models import Document, FieldMapping, Integration, Organization, WorkflowDefinition, WorkflowVersion
from relayforge.workflow_schema import SUPPORT_INVESTIGATION_V1, validate_workflow_definition

NORTHSTAR_DOCUMENTS = [
    {
        "title": "SSO login troubleshooting",
        "source_uri": "kb://northstar/sso-login",
        "content": (
            "If a customer cannot complete SSO login, verify IdP metadata, clock skew, and ACS URL. "
            "Ask the customer to retry in a private window after resetting the session cookie. "
            "Escalate only if the identity provider reports a tenant-wide outage."
        ),
    },
    {
        "title": "API rate limit guidance",
        "source_uri": "kb://northstar/rate-limits",
        "content": (
            "HTTP 429 responses include Retry-After. Clients should back off exponentially. "
            "Enterprise plans have a higher quota. Do not rotate API keys as a first response to rate limiting."
        ),
    },
    {
        "title": "Production incident communication",
        "source_uri": "kb://northstar/incidents",
        "content": (
            "When a production outage is confirmed, share the status page, avoid speculative root cause, "
            "and escalate to the incident commander. Customer responses require approval."
        ),
    },
    {
        "title": "API authentication errors",
        "source_uri": "kb://northstar/api-auth",
        "content": (
            "401 errors usually mean a missing or revoked token. 403 means the token is valid but lacks scope. "
            "Ask for the request identifier and never request raw secrets in tickets."
        ),
    },
]


def ensure_support_workflow(session: Session, organization_id: UUID) -> WorkflowVersion:
    validate_workflow_definition(SUPPORT_INVESTIGATION_V1)
    definition = session.scalar(
        select(WorkflowDefinition).where(
            WorkflowDefinition.organization_id == organization_id,
            WorkflowDefinition.workflow_key == "support-investigation",
        )
    )
    if definition is None:
        definition = WorkflowDefinition(
            id=uuid4(),
            organization_id=organization_id,
            workflow_key="support-investigation",
            name="Support investigation",
            status="published",
        )
        session.add(definition)
        session.flush()
    version = session.scalar(
        select(WorkflowVersion).where(
            WorkflowVersion.definition_id == definition.id,
            WorkflowVersion.version == 1,
        )
    )
    if version is None:
        version = WorkflowVersion(
            id=uuid4(),
            organization_id=organization_id,
            definition_id=definition.id,
            version=1,
            schema_version="1",
            definition=SUPPORT_INVESTIGATION_V1,
            status="published",
            published_at=datetime.now(UTC),
        )
        session.add(version)
        session.flush()
    return version


def ensure_northstar_documents(session: Session, organization: Organization) -> None:
    if organization.slug != "northstar-software":
        return
    existing = session.scalar(select(Document).where(Document.organization_id == organization.id))
    if existing is not None:
        return
    for item in NORTHSTAR_DOCUMENTS:
        session.add(
            Document(
                organization_id=organization.id,
                title=item["title"],
                source="northstar-docs",
                source_uri=item["source_uri"],
                content=item["content"],
                metadata_json={"simulated": True, "collection": "northstar-support"},
            )
        )
    session.flush()


def ensure_northstar_integration(session: Session, organization: Organization) -> None:
    if organization.slug != "northstar-software":
        return
    existing = session.scalar(
        select(Integration).where(
            Integration.organization_id == organization.id,
            Integration.connector_type == "northstar_support",
        )
    )
    if existing is not None:
        return
    integration = Integration(
        id=uuid4(),
        organization_id=organization.id,
        connector_type="northstar_support",
        name="Northstar simulated support",
        config={"base_url": get_settings().northstar_sim_url},
        status="simulated",
        simulated=True,
        enabled=True,
        last_test_status="simulated",
        verified_live=False,
    )
    session.add(integration)
    session.flush()
    session.add(
        FieldMapping(
            id=uuid4(),
            organization_id=organization.id,
            integration_id=integration.id,
            domain="support_ticket",
            mapping=NORTHSTAR_TICKET_MAPPING,
        )
    )
    session.add(
        FieldMapping(
            id=uuid4(),
            organization_id=organization.id,
            integration_id=integration.id,
            domain="customer",
            mapping=NORTHSTAR_CUSTOMER_MAPPING,
        )
    )
    session.flush()
