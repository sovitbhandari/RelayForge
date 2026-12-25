# RelayForge architecture

## System context

RelayForge sits between enterprise operators and the systems they already use. Users authenticate to a tenant, configure integrations, ingest events and documents, execute durable workflows, review AI recommendations, approve sensitive actions, and inspect outcomes.

```mermaid
C4Context
title RelayForge system context
Person(fde, "Forward Deployed Engineer")
Person(admin, "Customer Administrator")
Person(operator, "Operations Analyst")
Person(approver, "Human Approver")
Person(security, "Engineering and Security")
System(rf, "RelayForge", "Integration, workflow, AI investigation, approval, and evaluation platform")
System_Ext(support, "Support systems", "Zendesk or simulated support API")
System_Ext(github, "GitHub")
System_Ext(slack, "Slack")
System_Ext(pg, "Customer PostgreSQL")
System_Ext(crm, "Customer records / CRM APIs")
System_Ext(models, "Model providers", "OpenAI, Anthropic, or mock")
Rel(fde, rf, "Configures and diagnoses")
Rel(admin, rf, "Manages org, integrations, policies")
Rel(operator, rf, "Monitors and investigates")
Rel(approver, rf, "Approves sensitive actions")
Rel(security, rf, "Audits and validates boundaries")
Rel(rf, support, "Read tickets / write approved responses")
Rel(rf, github, "Search issues")
Rel(rf, slack, "Notify")
Rel(rf, pg, "Read operational records")
Rel(rf, crm, "Read customer context")
Rel(rf, models, "Structured generation and embeddings")
```

## Container architecture

Phase 1 shipped the control plane, web application, PostgreSQL, and Redis. Phase 2 adds Temporal, the workflow worker, the simulated Northstar API, and Temporal UI. Monitoring remains a later phase. The control-plane boundary is unchanged.

```mermaid
flowchart LR
  subgraph Clients
    Web[React web app]
    APIClient[API clients / service accounts]
  end

  subgraph ControlPlane["Control plane"]
    API[FastAPI modular monolith]
  end

  subgraph Data
    PG[(PostgreSQL + pgvector)]
    Redis[(Redis)]
  end

  subgraph Execution["Execution plane — Phase 2+"]
    Worker[Temporal worker]
    Temporal[Temporal]
  end

  subgraph External
    Sim[Simulated enterprise APIs]
    Live[Optional live providers]
  end

  Web --> API
  APIClient --> API
  API --> PG
  API --> Redis
  API --> Temporal
  Worker --> Temporal
  Worker --> PG
  Worker --> Sim
  Worker --> Live
```

## Component boundaries

### Control plane (`apps/api`)

Owns authentication, organizations, memberships, RBAC, API keys, audit records, and later integrations, events, workflows, approvals, evaluations, and administration.

The control plane schedules work. It does not execute long-running business workflows inline.

### Web application (`apps/web`)

Authenticated enterprise UI. All displayed operational data comes from the API. Empty states are used until later-phase data exists. Simulated environments are labeled.

### Workflow worker (`apps/worker`, Phase 2)

Runs Temporal workflows and activities. Uses tenant context on every activity. Authorizes tool and connector invocations independently of model output.

### Shared packages

Created only when functionality exists:

- `packages/domain` — shared domain types if both API and worker need them
- `packages/connectors` — connector SDK
- `packages/policies` — deterministic authorization and business policies
- `packages/agents` — bounded agent runtime
- `packages/retrieval` — ingestion and hybrid search
- `packages/workflows` — workflow schema and Temporal definitions
- `packages/evaluations` — evaluation runners
- `packages/shared` — cross-cutting utilities

Phase 1 keeps identity, authorization, and persistence inside `apps/api` to avoid empty packages.

### Customer packages (`customers/`)

Configuration, mappings, policies, datasets, and documentation. No forked runtime.

### Simulations (`simulations/`)

Deterministic local stand-ins for enterprise systems, including failure injection. Clearly labeled.

## Database model — Phase 1

```mermaid
erDiagram
  ORGANIZATION ||--o{ MEMBERSHIP : has
  USER ||--o{ MEMBERSHIP : belongs
  ROLE ||--o{ MEMBERSHIP : grants
  ROLE ||--o{ ROLE_PERMISSION : includes
  PERMISSION ||--o{ ROLE_PERMISSION : mapped
  USER ||--o{ REFRESH_TOKEN : issues
  ORGANIZATION ||--o{ API_KEY : owns
  USER ||--o{ API_KEY : creates
  ORGANIZATION ||--o{ AUDIT_RECORD : records
  ORGANIZATION ||--o{ SERVICE_ACCOUNT : owns

  ORGANIZATION {
    uuid id PK
    string name
    string slug
    string status
  }
  USER {
    uuid id PK
    string email
    string password_hash
    string status
  }
  MEMBERSHIP {
    uuid id PK
    uuid organization_id FK
    uuid user_id FK
    uuid role_id FK
    string status
  }
  ROLE {
    uuid id PK
    string name
    bool is_system
  }
  PERMISSION {
    uuid id PK
    string code
  }
  REFRESH_TOKEN {
    uuid id PK
    uuid user_id FK
    string token_hash
    uuid family_id
    timestamptz expires_at
    timestamptz revoked_at
  }
  API_KEY {
    uuid id PK
    uuid organization_id FK
    string key_prefix
    string key_hash
    jsonb scopes
    timestamptz expires_at
  }
  AUDIT_RECORD {
    uuid id PK
    uuid organization_id FK
    uuid actor_user_id
    string action
    string resource_type
    string outcome
  }
```

Later phases add integrations, events, documents, workflows, approvals, evaluations, and usage records, all tenant-owned where applicable.

## Tenant isolation model

Defense in depth:

1. Authentication identifies the user, service account, or API key.
2. Organization context is selected through `X-Organization-Id`.
3. The server verifies an active membership or key binding.
4. Application queries filter by `organization_id`.
5. PostgreSQL RLS enforces the same boundary for the `relayforge_app` role.
6. Tenant context is transaction-local (`set_config(..., true)`).
7. Tests use application credentials, not a bypass role.

```mermaid
sequenceDiagram
  participant C as Client
  participant API as FastAPI
  participant DB as PostgreSQL
  C->>API: Request + Bearer token + X-Organization-Id
  API->>API: Validate access token
  API->>DB: Begin transaction
  API->>DB: set_config user id, local
  API->>DB: Load membership for org
  alt No active membership
    API-->>C: 404 or 403
  else Authorized
    API->>DB: set_config organization id, local
    API->>DB: Query tenant data under RLS
    API-->>C: Response
  end
  API->>DB: Commit; local settings discarded
```

Users are global identities. Memberships bind users to organizations. Listing a user's organizations uses the user context. Tenant administration uses organization context.

## Authentication sequence

```mermaid
sequenceDiagram
  participant U as User
  participant API as FastAPI
  participant DB as PostgreSQL
  U->>API: POST /auth/login
  API->>DB: Load user by email
  API->>API: Verify password hash
  API->>DB: Store hashed refresh token
  API-->>U: Short-lived access token + rotated refresh token
  U->>API: API call with access token
  U->>API: POST /auth/refresh
  API->>DB: Revoke presented refresh token
  API->>DB: Store replacement token in same family
  API-->>U: New access and refresh tokens
```

Refresh-token reuse of a revoked token revokes the token family.

## Data ingestion sequence

```mermaid
sequenceDiagram
  participant C as Client
  participant API as FastAPI
  participant DB as PostgreSQL
  participant D as Outbox dispatcher
  participant T as Temporal
  C->>API: POST /api/v1/events
  API->>API: Authenticate and authorize organization
  API->>API: Validate support ticket event schema
  API->>DB: Insert event and outbox row in one transaction
  alt Duplicate source event
    API-->>C: 202 duplicate=true
  else Accepted
    API-->>C: 202 queued
    D->>DB: Claim pending outbox rows
    D->>T: Start SupportInvestigationWorkflow
    D->>DB: Mark outbox dispatched
  end
```

Accepted events are persisted before acknowledgement. The outbox is the recoverable handoff to Temporal. Exactly-once distributed execution is not claimed.

## Workflow execution sequence

```mermaid
sequenceDiagram
  participant T as Temporal
  participant W as Worker activities
  participant Sim as Simulated Northstar API
  participant K as Knowledge retriever
  participant AI as Mock AI provider
  participant DB as PostgreSQL
  T->>W: retrieve ticket and customer
  W->>Sim: GET ticket / customer
  T->>W: search knowledge and incidents
  W->>K: tenant-scoped keyword search
  W->>Sim: search incidents
  T->>W: investigate
  W->>AI: structured investigation
  W->>DB: persist steps and recommendation
  T->>W: create approval request
  T->>T: wait for approval signal
```

## AI tool authorization sequence (Phase 4+)

Agent proposes tool → schema validation → policy engine checks org, actor, tool risk, resource scope, and approval state → invocation recorded → result treated as untrusted data.

## Approval sequence

```mermaid
sequenceDiagram
  participant U as Approver
  participant API as FastAPI
  participant DB as PostgreSQL
  participant T as Temporal
  participant W as Worker
  participant Sim as Simulated Northstar API
  U->>API: POST /approvals/{id}/approve
  API->>API: Check approvals.decide
  API->>DB: Bind decision to stored parameter hash
  API->>T: Signal submit_decision
  T->>W: execute approved action
  W->>DB: Revalidate approval, expiry, hash, and action record
  W->>Sim: POST response with Idempotency-Key
  W->>DB: Record action outcome and audit history
```

## External action reliability model (Phase 2+)

Persist action record with stable identifier → execute with provider idempotency key when available → validate response → reconcile uncertain outcomes before retrying sensitive writes.

## Deployment architecture

Local: Docker Compose.

Cloud (Phase 7): ECS Fargate, RDS PostgreSQL, S3, Secrets Manager, ALB, Terraform. Production Temporal is a managed or properly self-hosted service, never the local development server.

## Authentication cookie model

The SPA keeps the short-lived access token in memory. Login sets an HttpOnly `rf_refresh` cookie scoped to `/api/v1/auth` and a readable `rf_csrf` cookie. Cookie refresh and logout require `X-CSRF-Token`. API clients may still send refresh tokens in JSON.

## Current implementation state

Phase 3 adds a reusable connector SDK, organization-scoped integration instances, encrypted credential references, SSRF-protected HTTP access, allowlisted PostgreSQL reads, CSV import, Slack and GitHub connectors, mapping, and Temporal synchronization jobs. The simulated Northstar API is a connector implementation. Hybrid RAG, live model providers, and evaluations remain later-phase work.

