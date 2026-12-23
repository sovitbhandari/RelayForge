from typing import Literal

from pydantic import BaseModel, Field


class EvidenceReference(BaseModel):
    source_type: Literal["ticket", "customer", "document", "incident"]
    source_id: str
    title: str
    excerpt: str


class ProposedExternalAction(BaseModel):
    action_type: Literal["support.ticket.respond"]
    target_resource: str
    parameters: dict[str, str]


class InvestigationResult(BaseModel):
    classification: str
    severity: Literal["low", "medium", "high", "critical"]
    investigation_summary: str
    evidence: list[EvidenceReference] = Field(min_length=1)
    recommended_resolution: str
    escalation_recommendation: str
    proposed_action: ProposedExternalAction
    uncertainty: Literal["low", "medium", "high"]
    provider: Literal["mock"]
    model: Literal["deterministic-support-mock-v1"]
