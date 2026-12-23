from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    display_name: str = Field(min_length=1, max_length=200)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str | None = Field(default=None, min_length=20, max_length=512)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str | None = None
    token_type: str = "bearer"
    expires_in: int


class UserResponse(ORMModel):
    id: UUID
    email: EmailStr
    display_name: str
    status: str
    created_at: datetime


class OrganizationCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    slug: str | None = Field(default=None, min_length=2, max_length=80, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class OrganizationUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)


class OrganizationResponse(ORMModel):
    id: UUID
    name: str
    slug: str
    status: str
    created_at: datetime
    role: str | None = None


class MembershipCreateRequest(BaseModel):
    email: EmailStr
    role: str


class MembershipUpdateRequest(BaseModel):
    role: str


class MembershipResponse(ORMModel):
    id: UUID
    organization_id: UUID
    user_id: UUID
    email: EmailStr
    display_name: str
    role: str
    status: str
    created_at: datetime


class RoleResponse(BaseModel):
    id: UUID
    name: str
    description: str
    permissions: list[str]


class PermissionResponse(ORMModel):
    id: UUID
    code: str
    description: str


class APIKeyCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    role: str = "Viewer"
    scopes: list[str] = Field(min_length=1)
    expires_at: datetime | None = None
    service_account_id: UUID | None = None


class APIKeyResponse(ORMModel):
    id: UUID
    organization_id: UUID
    name: str
    key_prefix: str
    scopes: list[str]
    role: str
    expires_at: datetime | None
    last_used_at: datetime | None
    revoked_at: datetime | None
    created_at: datetime
    secret: str | None = None


class ServiceAccountCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    role: str = "Operator"


class ServiceAccountResponse(ORMModel):
    id: UUID
    organization_id: UUID
    name: str
    role: str
    status: str
    created_at: datetime


class AuditRecordResponse(ORMModel):
    id: UUID
    organization_id: UUID | None
    actor_user_id: UUID | None
    actor_type: str
    action: str
    resource_type: str
    resource_id: str | None
    outcome: str
    correlation_id: str | None
    metadata: dict[str, object]
    created_at: datetime


class Page(BaseModel):
    items: list[object]
    total: int
    limit: int
    offset: int


class SupportTicketEventRequest(BaseModel):
    source: str = Field(default="northstar-support", min_length=1, max_length=80)
    source_event_id: str = Field(min_length=1, max_length=120)
    event_type: str = Field(default="support.ticket.created", pattern=r"^support\.ticket\.created$")
    schema_version: str = Field(default="1", min_length=1, max_length=32)
    ticket_id: str = Field(min_length=1, max_length=80)
    occurred_at: datetime | None = None
    causation_id: str | None = Field(default=None, max_length=64)
    subject: str | None = Field(default=None, max_length=240)
    body: str | None = Field(default=None, max_length=8000)


class DocumentCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    source: str = Field(default="northstar-docs", min_length=1, max_length=80)
    source_uri: str | None = Field(default=None, max_length=400)
    content: str = Field(min_length=1, max_length=20000)
    metadata: dict[str, object] = Field(default_factory=dict)


class ApprovalDecisionRequest(BaseModel):
    comment: str | None = Field(default=None, max_length=2000)
    action_params: dict[str, object] | None = None


class HealthResponse(BaseModel):
    status: str


class ReadyResponse(BaseModel):
    status: str
    database: str
    redis: str
