# RelayForge acceptance criteria

A phase is complete only when its gate is verified with executed commands and recorded results in `PROGRESS.md`. Intended behavior is not evidence.

## Phase 0 — Product requirements and architecture

- `PRODUCT_REQUIREMENTS.md`, `ARCHITECTURE.md`, `IMPLEMENTATION_PLAN.md`, `ACCEPTANCE_CRITERIA.md`, `PROGRESS.md`, and `CONTRIBUTING.md` exist.
- Initial threat model exists and covers the risks in `PROJECT_SPEC.md` section 28.
- Initial ADRs exist for the decisions listed in section 37.
- Customer discovery templates exist and label synthetic discovery as hypothetical.
- Northstar vertical slice is defined with actors, systems, sequence, and success criteria.
- Requirements documents do not contradict `PROJECT_SPEC.md`.
- Architecture does not introduce unjustified infrastructure.

## Phase 1 — Runnable platform foundation

Application startup:

- `make setup` and `make dev` start the stack through documented commands.
- `GET /health` returns liveness.
- `GET /ready` succeeds only when PostgreSQL is reachable.

Authentication:

- A user can register and log in.
- Access tokens are short-lived.
- Refresh rotates the refresh token.
- Reuse of a revoked refresh token is rejected and revokes the token family.
- Logout revokes the presented refresh token.
- Invalid credentials fail without revealing whether the email exists, using a generic error.

Organizations and tenancy:

- Two organizations can be created.
- A user can belong to both organizations and switch context.
- A member of organization A cannot read or modify organization B memberships, settings, API keys, or audit records.
- Cross-tenant attempts are tested with the application database role.
- Missing or unauthorized `X-Organization-Id` fails closed.

Authorization:

- System roles exist: Owner, Administrator, Workflow Developer, Operator, Approver, Viewer.
- Permission checks are enforced on the server.
- A Viewer cannot manage memberships.
- An Owner can manage organization members.

Frontend:

- The web application communicates with the actual backend.
- Login, organization switching, and member listing use live API data.
- Unauthenticated users cannot access administration views.

Quality:

- Backend unit and integration tests for Phase 1 pass.
- Frontend typecheck and unit tests pass.
- Linting passes.
- No secrets are committed.

## Phase 2 — First complete vertical slice

- A ticket event triggers an end-to-end workflow.
- The workflow generates a structured recommendation with evidence.
- A human can approve the proposed action.
- The approved action executes through a simulated connector.
- Execution history is visible.
- Duplicate event submission is handled.
- No paid external APIs are required.

Verified on 2026-12-23 with `pytest`, `scripts/demo_phase2.py`, a rejection scenario, a worker-restart scenario, and a browser walkthrough. Results are recorded in `PROGRESS.md`.

## Phase 3 — Reusable enterprise integration engine

- Multiple data sources are functional.
- Authentication and rate-limiting errors are handled.
- Synchronization is recoverable.
- At least one real integration can be verified when credentials are provided.

Verified on 2026-12-23 with connector contract tests, synchronization recovery tests, Playwright, and the Northstar demo. Live GitHub and Slack verification was blocked because authorized credentials were unavailable. Results are recorded in `PROGRESS.md`.

## Phase 4 — Applied AI and policy enforcement

- AI outputs are validated.
- Recommendations include evidence.
- Unauthorized tools are blocked.
- Tenant boundaries hold during retrieval.
- Repeatable evaluations execute successfully.
- Mock and live provider results are clearly separated.

## Phase 5 — Customer implementation expansion

- Northstar and Meridian workflows are demonstrable.
- Shared core application code is reused.
- Customer behavior changes through configuration.
- Both customers have reproducible evaluation results.
- Operational metrics are derived from actual executions.

## Phase 6 — Reliability, security, and operational maturity

- Worker restart recovery is demonstrated.
- Duplicate events are tested.
- Sensitive actions cannot bypass approvals.
- Failure states are observable.
- Security tests pass.
- Actual performance results are recorded.

## Phase 7 — Cloud deployment and customer onboarding

- Terraform validates.
- Container images build.
- Deployment instructions are complete.
- Infrastructure costs and limitations are documented.
- A live deployment is verified only if explicitly authorized and performed.

## Phase 8 — Portfolio completion

- A new developer can reproduce the local demo.
- Test results are documented.
- Core workflows remain functional.
- No unverified claims are presented.
- Documentation communicates technical engineering and customer value.

## Feature definition of done

Applies to every feature, independent of phase:

- Actual functionality exists
- Relevant APIs are implemented
- Authorization is enforced
- Validation is implemented
- Failure handling exists
- Appropriate tests exist and have been executed
- Important edge cases are covered
- Documentation is updated
- No secrets are exposed
- No unrelated functionality is broken
- The feature is integrated with the rest of the application
- Known limitations are documented
