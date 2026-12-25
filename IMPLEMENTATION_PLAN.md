# RelayForge implementation plan

This is the authoritative implementation roadmap. Product requirements live in `PROJECT_SPEC.md` and `PRODUCT_REQUIREMENTS.md`. Do not silently drop requirements. If a requirement must change, record the reason and consequences in `PROGRESS.md`.

## Execution rules

- Implement phases in order.
- Verify the current phase acceptance gate before starting the next phase.
- Prefer the smallest working vertical slice over horizontal expansion.
- Create packages only when implementing meaningful functionality.
- Keep the local demo independent of paid APIs.

## Phase 0 — Product requirements and architecture

Status: complete when the documents listed below exist and have been reviewed for consistency.

Tasks:

- [x] Create `PRODUCT_REQUIREMENTS.md`
- [x] Create `ARCHITECTURE.md`
- [x] Create `IMPLEMENTATION_PLAN.md`
- [x] Create `ACCEPTANCE_CRITERIA.md`
- [x] Create `PROGRESS.md`
- [x] Create initial threat model
- [x] Create initial ADRs
- [x] Create customer discovery templates
- [x] Define the Northstar Software vertical slice
- [x] Identify essential dependencies and local setup requirements
- [x] Review the plan for unnecessary complexity

Acceptance gate: requirements consistent, architecture documented, vertical slice defined, major risks identified.

## Phase 1 — Runnable platform foundation

Status: acceptance gate verified on 2026-12-21 and independently re-verified on 2026-12-23.

Tasks:

- [x] FastAPI application with health, readiness, request IDs, typed errors
- [x] React application shell with login, organization switching, and administration views backed by the API
- [x] PostgreSQL models for identity, membership, RBAC, refresh tokens, API keys, service accounts, audit records
- [x] Alembic migrations, including RLS and application database role
- [x] Authentication: register, login, refresh rotation, logout/revocation, current user
- [x] Organization management and organization switching
- [x] System roles and permission checks
- [x] Tenant isolation enforced in application queries and PostgreSQL RLS
- [x] Docker Compose for PostgreSQL/pgvector, Redis, API, and web
- [x] Makefile commands that actually run
- [x] Seed data for two local synthetic organizations
- [x] Initial CI for lint, typecheck, unit tests, and frontend checks
- [x] Tests for authentication, organization creation, and cross-tenant denial

Out of scope for Phase 1:

- Temporal workflows
- Connector SDK
- Knowledge ingestion and RAG
- Live or mock model providers
- Approval execution of external actions
- Customer workflow configuration beyond identity seed data

Acceptance gate: see `ACCEPTANCE_CRITERIA.md` Phase 1.

## Phase 2 — First complete vertical slice

Status: acceptance gate verified on 2026-12-23. Phase 3 may start next.

- [x] Support event ingestion and simulated support integration
- [x] Minimal knowledge search
- [x] Deterministic mock model
- [x] Temporal workflow
- [x] Approval queue
- [x] Simulated external action
- [x] Execution history
- [x] Duplicate event handling

Do not build a general-purpose visual workflow editor in this phase.

Acceptance gate: see `ACCEPTANCE_CRITERIA.md` Phase 2.

## Phase 3 — Reusable enterprise integration engine

Status: acceptance gate verified on 2026-12-23. Live GitHub and Slack verification remains blocked until authorized credentials are provided. Phase 4 may start next.

- [x] Connector SDK
- [x] Generic REST, PostgreSQL, CSV, Slack, GitHub connectors
- [x] Durable event handoff / transactional outbox
- [x] Incremental synchronization and normalization
- [x] Connector contract tests
- [x] Optional verification of one live integration when credentials are provided

## Phase 4 — Applied AI and policy enforcement

- OpenAI and Anthropic providers plus mock provider already used in Phase 2
- Structured generation
- Enterprise RAG with hybrid retrieval
- Tool registry and bounded agent runtime
- Policy engine and prompt-injection defenses
- Evaluation framework

## Phase 5 — Customer implementation expansion

- Complete Northstar Software configuration and dataset (>= 30 scenarios)
- Complete Meridian Logistics configuration and dataset (>= 30 scenarios)
- Customer-specific policies and mappings
- Implementation documentation
- End-to-end acceptance tests
- Shared core reused through configuration

## Phase 6 — Reliability, security, and operational maturity

- Advanced retries and external action reconciliation
- Failure simulation
- OpenTelemetry, Prometheus, Grafana
- Security hardening and security tests
- Runbooks, load tests, retention controls

## Phase 7 — Cloud deployment and customer onboarding

- Modular Terraform for AWS
- Secret management and deployment pipeline
- Customer-owned deployment documentation
- Pilot readiness materials
- Terraform validate without automatically applying paid infrastructure

## Phase 8 — Portfolio completion

- Optional Summit Construction implementation
- Final README, screenshots of working functionality, demo script
- Case studies, architecture walkthrough, final evaluation report
- Known limitations and future roadmap

## Complexity review

Decisions taken to keep the first increment honest and small:

- Modular monolith rather than microservices
- PostgreSQL as the system of record; Redis for ephemeral coordination, not as a second source of truth
- No Temporal in the Phase 1 runtime path; adding it before identity and tenancy would hide authorization bugs behind workflow machinery
- No Kafka; event handoff will use PostgreSQL plus an outbox
- No separate applications per customer
- Frontend Phase 1 surfaces only identity, tenancy, and administration; later pages appear when their APIs exist

## Local setup requirements

Required:

- Docker and Docker Compose
- Python 3.12
- Node.js 22+
- Make

Optional later:

- OpenAI or Anthropic credentials for live model mode
- Slack, GitHub, or other provider credentials for live connector verification
- AWS credentials only if a human explicitly authorizes a live deployment

See `docs/architecture/local-setup.md`.
