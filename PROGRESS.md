# RelayForge progress

## Current phase

Phase 3 — Reusable enterprise integration engine

Phase 1, Phase 2, and Phase 3 acceptance criteria have been verified with executed commands. Phase 4 has not started.

## Completed tasks

### Phase 0

- Created `PRODUCT_REQUIREMENTS.md`, `ARCHITECTURE.md`, `IMPLEMENTATION_PLAN.md`, `ACCEPTANCE_CRITERIA.md`, `PROGRESS.md`, and `CONTRIBUTING.md`
- Created the initial threat model, permission matrix, ADRs, discovery templates, and Northstar vertical slice definition
- Reviewed the plan and kept Phase 1 limited to identity, tenancy, local runtime, and CI

### Phase 1

- FastAPI control plane with health, readiness, request IDs, and typed errors
- PostgreSQL identity models, Alembic migrations, RLS, and least-privilege application role
- Authentication with Argon2, short-lived access tokens, refresh-token rotation, reuse detection, and logout revocation
- Organization creation, membership management, system roles, and server-side permission checks
- React application with login, organization switching, overview, members, roles, API keys, audit, and settings backed by the API
- Docker Compose for PostgreSQL/pgvector, Redis, API, and web
- Makefile commands, synthetic seed data, and initial GitHub Actions CI

Independent Phase 1 re-verification on 2026-12-23 found and fixed:

- Browser tokens moved from `sessionStorage` to an in-memory access token plus HttpOnly refresh cookies and CSRF double-submit protection
- API key and service-account request authentication with scope intersection
- Administrator Owner-assignment blocked
- API key scopes required; empty scopes no longer grant all permissions
- Nested audit metadata redaction

### Phase 2

- Organization-scoped support event ingestion with validation, correlation IDs, deduplication, and processing status
- Transactional outbox and Temporal dispatcher
- Simulated Northstar support API with labeled fixtures and failure injection
- Temporal support investigation workflow with activities, retries, approval wait, and recovery
- Versioned workflow definitions and organization-scoped execution/step history
- Tenant-scoped keyword knowledge retrieval behind a retriever interface
- Deterministic mock AI provider with Pydantic-validated structured output
- Persistent approval queue, Temporal signals, parameter binding, expiration, and duplicate-action protection
- React pages for tickets, workflows, executions, approvals, knowledge, and integrations
- Local Compose services for Temporal, Temporal UI, simulations, and the worker

### Phase 3

- Connector SDK, registry, capability advertisements, and shared runtime authorization
- Generic REST, PostgreSQL, CSV, Slack, GitHub, and simulated Northstar connectors
- Encrypted credential references, environment-backed development credentials, revocation, and nested secret redaction
- Integration lifecycle states that distinguish configured, simulated, connected, auth failure, degraded, rate limited, and disabled
- Declarative field mappings and normalized records with provenance
- Organization-scoped Temporal synchronization jobs with checkpoints that do not advance past failed pages
- SSRF destination policy with development allowlisting, redirect revalidation, address pinning, and credential stripping on cross-host redirects
- Integration catalog, configuration, testing, discovery, mapping, CSV preview, health, metrics, and synchronization UI
- Connector contract tests, security regression tests, and Playwright coverage of critical frontend flows

## Remaining tasks

Phase 4:

- OpenAI and Anthropic providers
- Structured generation
- Enterprise RAG with hybrid retrieval
- Tool registry and bounded agent runtime
- Policy engine and prompt-injection defenses
- Evaluation framework

Later phases remain as listed in `IMPLEMENTATION_PLAN.md`.

## Last verified application state

Verified on 2026-12-23:

- Independent Phase 1 security review and regression tests
- Phase 2 Northstar demo after the Phase 3 connector migration: NS-1001 succeeded, 1 simulated action, duplicate `true`
- `make lint` passed (Ruff, mypy on 72 files, ESLint, TypeScript)
- `make test` passed: backend 57, frontend unit 1
- Frontend production build passed
- Playwright: 4 passed
- Live GitHub and Slack verification was blocked because authorized credentials were not present
- `make verify-live` exited 2 and printed the missing credential requirements

## Files modified

Phase 0 documentation, Phase 1 API/web/Compose, Phase 1 security hardening, Phase 2 API/worker/simulations/web, Phase 3 connectors, credentials, synchronization, tests, ADRs, guides, and runbooks.

## Test commands executed

```
make lint
make test
cd apps/web && npm run build
cd apps/web && npx playwright test
make demo
make verify-live
```

## Actual test outcomes

Phase 3 verification on 2026-12-23:

- Backend: 57 passed
- Frontend unit tests: 1 passed
- Playwright: 4 passed
- Ruff: passed
- mypy: passed
- ESLint: passed
- TypeScript: passed
- Frontend production build: passed
- Live demo: succeeded, 1 simulated action, duplicate `true`
- Live GitHub/Slack verification: blocked, credentials unavailable

CSV synchronization recovery test failed a job with an invalid row and did not treat the checkpoint as a successful advance. A later valid CSV job succeeded through Temporal and stored 2 normalized records.

## Known failures

None in the verified Phase 1, Phase 2, or Phase 3 suites after isolating the pytest Temporal task queue from the Compose worker.

## Blockers

Live GitHub and Slack verification requires authorized credentials that were not available in this environment.

## Architecture decisions

See `docs/adr/`.

- Temporal for durable workflow execution
- Transactional outbox from PostgreSQL to Temporal
- HttpOnly refresh cookies plus CSRF for the SPA
- Keyword retriever interface that can later add pgvector without rewriting the workflow
- Deterministic mock AI as the only local provider
- Connector SDK kept inside `apps/api`
- Encrypted credential references instead of plaintext integration secrets
- SSRF destination policy with a narrow development allowlist
- Synchronization checkpoints advanced only after a page is stored

Local PostgreSQL is published on host port 5433 because this machine already has another PostgreSQL listener on 5432.

## Outstanding security concerns

- Access tokens remain in SPA memory and can be stolen by XSS while a page is open
- CSRF protection depends on the readable `rf_csrf` cookie and `X-CSRF-Token` header
- RLS depends on the application setting transaction-local context. Application authorization remains mandatory.
- Audit rows are append-oriented by application grants, not tamper-proof against a privileged database administrator.
- Simulated and fixture integrations do not prove live connector or live-model security
- Prompt injection is mitigated by approval and typed actions; the mock provider does not execute ticket instructions
- Slack `chat.postMessage` has no provider idempotency key

## Known limitations

- Retrieval is keyword search, not hybrid RAG
- GitHub and Slack contract tests use local fixtures; live provider verification was not executed
- The mock provider is deterministic and is not a live LLM
- Evaluation datasets and measured customer outcomes are not implemented
- Workflow cancellation, visual editing, and arbitrary triggers are not implemented
- The Northstar dataset currently contains a small synthetic ticket and document set, not the Phase 5 30-scenario corpus
- CSV imports are partial-success, not atomic
- The PostgreSQL connector uses allowlisted SELECT queries against a synthetic `customer_ops` database; the logistics workflow is not implemented
- `make evaluate` fails clearly until Phase 4
- Docker Compose API and worker reach simulation fixtures as `simulations:8090`; host-run API processes use `localhost:8090`

## Next recommended task

Begin Phase 4 only after treating the Phase 3 gate as complete: add live model providers, hybrid retrieval, a bounded tool runtime, policy enforcement, and evaluations without weakening connector authorization or approval boundaries.
