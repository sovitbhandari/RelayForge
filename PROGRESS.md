# RelayForge progress

## Current phase

Phase 2 — First complete vertical slice

Phase 1 and Phase 2 acceptance criteria have been verified with executed commands. Phase 3 has not started.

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

## Remaining tasks

Phase 3:

- Connector SDK
- Generic REST, PostgreSQL, CSV, Slack, GitHub connectors
- Incremental synchronization and normalization
- Connector contract tests

Later phases remain as listed in `IMPLEMENTATION_PLAN.md`.

## Last verified application state

Verified on 2026-12-23:

- Independent Phase 1 security review and regression tests
- `docker compose up --build -d` started PostgreSQL, Redis, Temporal, Temporal UI, simulations, API, worker, and web
- `GET /health` returned `{"status":"ok"}`
- `GET /ready` returned database and Redis OK
- Cookie login for `olivia.t@example.org` omitted `refresh_token` from JSON and set `rf_refresh`
- Organization switching changed Meridian Logistics to Northstar Software in the browser
- Live demo submitted NS-1001, waited for approval, executed one simulated action, and rejected a duplicate event
- Rejection of NS-1002 produced no simulated write
- Worker stop during approval wait recovered after restart and completed NS-1003 with one simulated action
- Browser walkthrough submitted NS-1004, inspected evidence, approved the response, and observed a succeeded execution
- Viewer submission from the UI returned a permission error
- Duplicate UI submission of `evt-ui-ns-1004` reported duplicate handling

Publication re-verification on 2026-12-23:

- `make lint` passed (Ruff, mypy, ESLint, TypeScript)
- `make test` passed: backend 36, frontend unit 1
- Frontend production build passed
- `docker compose config` passed
- `docker compose build` succeeded for API, worker, web, and simulations
- Live `make demo` succeeded with one simulated action and duplicate `true`
- Working-tree secret scan found only labeled synthetic demo defaults
- Browser E2E was not re-run during publication; the earlier 2026-12-23 browser walkthrough remains the last UI verification

## Files modified

Phase 0 documentation, Phase 1 API/web/Compose, Phase 1 security hardening, Phase 2 API/worker/simulations/web, tests, ADRs, operational runbooks, and public repository documentation.

## Test commands executed

```
make lint
make test
cd apps/web && npm run build
docker compose config
docker compose build
docker compose up --build -d
make demo
```

Earlier live commands covered rejection, worker restart, cookie login, audit inspection, and browser UI flows. Those live scenarios were not all re-executed during publication.

## Actual test outcomes

Publication re-run on 2026-12-23:

- Backend: 36 passed
- Frontend unit tests: 1 passed
- Ruff: passed
- mypy: passed
- ESLint: passed
- TypeScript: passed
- Frontend production build: passed
- Docker Compose config: passed
- Docker image builds: passed
- Live demo: succeeded, 1 simulated action, duplicate `true`

Earlier Phase 2 live results, not all re-run during publication:

- Live rejection: execution `rejected`, 0 simulated actions
- Live worker restart: execution `succeeded`, 1 simulated action for NS-1003
- Browser E2E: NS-1004 investigation succeeded after UI approval

## Known failures

None in the verified Phase 1 or Phase 2 suites after isolating the pytest Temporal task queue from the Compose worker.

## Blockers

None.

## Architecture decisions

See `docs/adr/`.

- Temporal for durable workflow execution
- Transactional outbox from PostgreSQL to Temporal
- HttpOnly refresh cookies plus CSRF for the SPA
- Keyword retriever interface that can later add pgvector without rewriting the workflow
- Deterministic mock AI as the only local provider

Local PostgreSQL is published on host port 5433 because this machine already has another PostgreSQL listener on 5432.

## Outstanding security concerns

- Access tokens remain in SPA memory and can be stolen by XSS while a page is open
- CSRF protection depends on the readable `rf_csrf` cookie and `X-CSRF-Token` header
- RLS depends on the application setting transaction-local context. Application authorization remains mandatory.
- Audit rows are append-oriented by application grants, not tamper-proof against a privileged database administrator.
- Simulated integrations and the mock provider do not prove live connector or live-model security
- Prompt injection is mitigated by approval and typed actions; the mock provider does not execute ticket instructions

## Known limitations

- Retrieval is keyword search, not hybrid RAG
- Only a simulated Northstar support API exists; GitHub and Slack connectors are not implemented
- The mock provider is deterministic and is not a live LLM
- Evaluation datasets and measured customer outcomes are not implemented
- Workflow cancellation, visual editing, and arbitrary triggers are not implemented
- The Northstar dataset currently contains a small synthetic ticket and document set, not the Phase 5 30-scenario corpus
- `make evaluate` fails clearly until Phase 4
- Frontend end-to-end coverage was executed in the browser against the running application; there is no Playwright suite in CI yet
- Integration status currently reports the simulated Northstar API for organizations that can read integrations

## Next recommended task

Begin Phase 3 only after treating the Phase 2 gate as complete: implement the reusable connector SDK and replace simulated reads/writes with connector contracts while preserving the Northstar slice.
