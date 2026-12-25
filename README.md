# RelayForge

RelayForge is an open-source enterprise platform for connecting fragmented operational systems, orchestrating durable workflows, investigating issues with evidence-backed AI, and requiring human approval before sensitive actions.

Organizations typically keep customer records, tickets, documents, and incident history in separate tools. RelayForge is built for the implementation work that sits between those systems: authenticate to a tenant, ingest events, retrieve context, recommend an action, wait for an authorized approver, and record what actually happened.

The repository is a modular monolith plus independent workflow workers. Customer-specific behavior is introduced through configuration, mappings, policies, and workflow definitions. Core application code is shared.

This project was implemented with AI-assisted engineering. Claims in this README are limited to behavior that has been implemented and verified locally.

## Business problems

RelayForge targets recurring Forward Deployed Engineering problems:

- Operational data is split across support tools, CRMs, documentation, databases, and internal APIs.
- Investigation work depends on gathering evidence before a person can recommend a response.
- Sensitive writes, such as sending a customer reply, must remain under human control.
- The same platform must serve multiple customers without forking the application.
- Local evaluation must be possible without paid cloud services or model subscriptions.

## Customer implementations

Synthetic customer environments are included so the platform can be demonstrated without real customer data.

| Environment | Status | Notes |
| --- | --- | --- |
| Northstar Software (SaaS support) | Phase 2 vertical slice | Simulated support API, synthetic tickets and documents, labeled as simulated |
| Meridian Logistics | Discovery only | Hypothetical discovery record; logistics workflow is not implemented |
| Summit Construction | Discovery only | Hypothetical discovery record; construction workflow is not implemented |

Northstar Software, Meridian Logistics, and Summit Construction are fictional. Discovery files are hypothetical and are not records of real customer interviews.

## Current capabilities

Verified locally after Phase 2, with Phase 3 connector work continuing from that slice:

- Multi-tenant identity: registration, login, organization membership, roles, API keys, and audit records
- PostgreSQL persistence with row-level security and a least-privilege application role
- Durable support-event ingestion with validation, correlation IDs, and duplicate handling
- Transactional outbox from PostgreSQL to Temporal
- Temporal support investigation workflow with retries, approval wait, and worker recovery
- Simulated Northstar support API for ticket reads, customer context, incident search, and approved writes
- Tenant-scoped keyword knowledge retrieval
- Deterministic mock AI provider that returns schema-validated recommendations with evidence
- Human approval before a simulated customer response is written
- React application for administration, tickets, workflows, executions, approvals, knowledge, and integrations

Phase 3 adds a connector SDK, REST, PostgreSQL, CSV, Slack, GitHub, and simulated Northstar connectors, mapping, and synchronization. Live GitHub or Slack verification is recorded only when authorized credentials are actually used.

Not implemented yet:

- Live Zendesk, Salesforce, or Google Drive connectors
- Hybrid retrieval with embeddings
- Live model providers
- Evaluation datasets and measured customer outcomes
- Terraform deployment
- Production monitoring stack

## Architecture

```
React web app ──► FastAPI control plane ──► PostgreSQL + Redis
                         │
                         ▼
                 Temporal + worker ──► simulated enterprise APIs
                                   └──► knowledge retrieval and mock AI
```

- `apps/api` owns authentication, tenancy, events, approvals, knowledge, and administration.
- `apps/worker` executes Temporal workflows and dispatches the transactional outbox.
- `simulations/northstar` provides a labeled local support API.
- `customers/` holds synthetic customer configuration and discovery notes.
- `docs/` contains architecture, ADRs, security documents, and runbooks.

Control-plane APIs stay separate from workflow execution. Deterministic business rules stay separate from probabilistic AI output. External systems are treated as unreliable. Retrieved content is treated as untrusted.

See `ARCHITECTURE.md` and `docs/architecture/northstar-vertical-slice.md`.

## Enterprise integrations

The connector SDK lives in the API package. Organizations can configure multiple instances of REST, PostgreSQL, CSV, Slack, GitHub, and the simulated Northstar support connector. Customer field names stay in mappings. Simulated and fixture connections are labeled and are not reported as live verification.

Live GitHub and Slack checks are opt-in through `make verify-live` and require authorized credentials. See `docs/guides/`.

## AI capabilities

The local demo uses a deterministic mock provider. It produces structured investigation output, including a drafted response and cited evidence identifiers. Ticket text cannot authorize tools or skip approval.

A live model provider is not included. Mock results must not be interpreted as measured model quality.

## Workflow orchestration

Temporal is the durable execution engine. Support investigation is represented as a versioned workflow:

1. Validate and persist the inbound event.
2. Start or resume a Temporal execution through the outbox dispatcher.
3. Retrieve ticket, customer, knowledge, and incident context.
4. Generate a structured recommendation.
5. Create an approval request and wait.
6. After approval, perform one simulated write with a stable action identifier.
7. Record step history for operators.

Duplicate source event IDs do not start a second successful investigation. Rejected approvals produce no simulated write.

## Security

Implemented controls include Argon2 password hashing, short-lived access tokens, refresh-token rotation and reuse detection, server-side RBAC, organization membership checks, PostgreSQL RLS, transaction-local tenant context, HttpOnly refresh cookies, and CSRF protection for the web application.

RelayForge does not claim SOC 2, HIPAA, GDPR, or similar certification. Application audit records are not tamper-proof against privileged infrastructure administrators. See `SECURITY.md` and `docs/security/threat-model.md`.

## Testing

Local quality commands:

```
make lint
make test
make e2e
```

The backend suite covers authentication, tenant isolation, authorization, event deduplication, approval enforcement, mock AI validation, and workflow recovery. Tenant-isolation tests use the application database role.

Frontend checks include ESLint, TypeScript, unit tests, and a production build.

Playwright covers login, organization switching, role restrictions, Northstar ticket submission, execution monitoring, approval and rejection, integration configuration, connection testing, CSV import, and synchronization monitoring.

## Deployment

The supported deployment path today is local Docker Compose:

- PostgreSQL with pgvector
- Redis
- Temporal and Temporal UI
- Simulated Northstar API
- FastAPI control plane
- Temporal worker
- React web application

Terraform and a verified cloud deployment are later-phase work. Production mode refuses to start when clearly labeled development secrets are still configured.

## Local development

Requirements:

- Docker and Docker Compose
- Python 3.12
- Node.js 22+
- Make

```
cp .env.example .env
make setup
make seed
make dev
```

- API: http://localhost:8000
- OpenAPI: http://localhost:8000/docs
- Web: http://localhost:5173
- Temporal UI: http://localhost:8080
- Simulated Northstar API: http://localhost:8090

`.env.example` contains synthetic development defaults. They must not be used in production.

### Local synthetic demo credentials

These accounts exist only after `make seed`. They are not production credentials.

Password for all seeded users: `RelayForge-Demo-Only-1`

| Email | Organization access |
| --- | --- |
| olivia.t@example.org | Northstar Software, Owner |
| yuki.t@example.com | Northstar Software, Approver |
| george.a@example.org | Northstar Software, Viewer |
| victor.l@example.com | Meridian Logistics, Owner |
| victor.l@example.com | Northstar Software and Meridian Logistics, Administrator |

### Demo walkthrough

1. Start the stack with `make dev`.
2. Open http://localhost:5173 and sign in as `olivia.t@example.org`.
3. Switch to Northstar Software if needed.
4. Open Tickets and submit `NS-1001` with a new source event ID.
5. Open Executions and inspect the step timeline until the workflow waits for approval.
6. Sign in as `yuki.t@example.com` or use an Administrator/Owner account, open Approvals, review evidence, and approve or reject.
7. Confirm the execution completes and the simulated action is recorded.
8. Resubmit the same source event ID and confirm duplicate processing is prevented.

`make demo` runs the happy-path slice against the local API. Detailed recovery and rejection steps are in `docs/runbooks/local-demo.md`.

## Useful commands

```
make test
make lint
make demo
make logs
make down
```

`make evaluate` exits with an error until the evaluation framework is implemented.

## Verified results

Recorded in `PROGRESS.md` after local execution on 2026-12-23:

- Backend tests: 36 passed
- Frontend unit tests: 1 passed
- Ruff, mypy, ESLint, TypeScript, and the frontend production build passed
- Live Northstar demo completed with one simulated action and duplicate rejection
- Approval rejection produced no simulated write
- Worker restart during approval wait recovered and completed with one simulated action

These results describe the synthetic local environment. They are not customer outcomes.

## Known limitations

- Retrieval is keyword search, not hybrid RAG.
- Only a simulated Northstar support API is available.
- The mock provider is deterministic and is not a live LLM.
- Evaluation datasets, baselines, and customer implementation reports are not implemented.
- Workflow cancellation, visual editing, and arbitrary triggers are not implemented.
- The synthetic ticket and document set is small.
- Access tokens remain in SPA memory and can be stolen by XSS while a page is open.
- Simulated integrations do not prove live connector security.

## Documentation

- `PROJECT_SPEC.md` — product specification
- `PRODUCT_REQUIREMENTS.md`
- `ARCHITECTURE.md`
- `IMPLEMENTATION_PLAN.md`
- `ACCEPTANCE_CRITERIA.md`
- `PROGRESS.md`
- `SECURITY.md`
- `CONTRIBUTING.md`
- `docs/security/threat-model.md`
- `docs/architecture/northstar-vertical-slice.md`
- `docs/runbooks/local-demo.md`
- `customers/saas-support/IMPLEMENTATION.md`

## License

Apache License 2.0
