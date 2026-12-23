from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError

from relayforge.errors import AppError

ALLOWED_STEP_TYPES = {
    "connector.read",
    "knowledge.search",
    "incident.search",
    "ai.investigate",
    "human.approval",
    "connector.action",
}


class WorkflowTrigger(BaseModel):
    type: Literal["webhook", "manual"]
    event_type: str


class WorkflowStep(BaseModel):
    id: str = Field(min_length=1, max_length=80)
    type: str
    connector: str | None = None
    operation: str | None = None
    policy: str | None = None


class WorkflowDefinitionDocument(BaseModel):
    workflow_id: str
    version: int = Field(ge=1)
    trigger: WorkflowTrigger
    steps: list[WorkflowStep] = Field(min_length=1)
    timeouts: dict[str, int] = Field(default_factory=dict)


SUPPORT_INVESTIGATION_V1: dict[str, Any] = {
    "workflow_id": "support-investigation",
    "version": 1,
    "trigger": {"type": "webhook", "event_type": "support.ticket.created"},
    "timeouts": {"activity_seconds": 30, "approval_seconds": 86400},
    "steps": [
        {
            "id": "retrieve_ticket",
            "type": "connector.read",
            "connector": "northstar-support",
            "operation": "get_ticket",
        },
        {
            "id": "retrieve_customer",
            "type": "connector.read",
            "connector": "northstar-support",
            "operation": "get_customer",
        },
        {"id": "retrieve_evidence", "type": "knowledge.search"},
        {"id": "search_incidents", "type": "incident.search"},
        {"id": "investigate", "type": "ai.investigate"},
        {"id": "approve_response", "type": "human.approval", "policy": "external-communication"},
        {"id": "update_ticket", "type": "connector.action", "operation": "add_response"},
    ],
}


def validate_workflow_definition(document: dict[str, Any]) -> WorkflowDefinitionDocument:
    try:
        parsed = WorkflowDefinitionDocument.model_validate(document)
    except ValidationError as exc:
        raise AppError(
            "invalid_workflow",
            "Workflow definition failed schema validation.",
            400,
            {"errors": exc.errors()},
        ) from exc
    unknown = [step.type for step in parsed.steps if step.type not in ALLOWED_STEP_TYPES]
    if unknown:
        raise AppError(
            "invalid_workflow",
            "Workflow definition contains unsupported step types.",
            400,
            {"types": unknown},
        )
    return parsed
