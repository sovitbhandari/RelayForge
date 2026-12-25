# RelayForge initial threat model

Status: revised for Phase 3. Live-model and evaluation threats remain incomplete until those phases land.

This document does not claim compliance certification.

## Scope

In scope:

- Multi-tenant control plane
- Authentication and session management
- Organization administration
- Future connectors, webhooks, workflows, approvals, retrieval, and AI tools

Out of scope for claimed guarantees:

- Compromise of cloud provider infrastructure
- Privileged database administrator tampering with audit rows
- Physical device compromise of an operator workstation

## Assets

- Tenant operational data
- Credentials and API keys
- Session and refresh tokens
- Approval decisions
- Audit records
- Model prompts and retrieved documents
- Integration configuration

## Actors

- Unauthenticated internet client
- Authenticated user with a legitimate role
- Authenticated user attempting privilege escalation
- Tenant A user attempting to access Tenant B
- Compromised integration or webhook sender
- Malicious content inside tickets, documents, or tool results
- Curious or malicious model output
- Insider with application-operator access

## Trust boundaries

1. Browser to API
2. API to PostgreSQL
3. API or worker to Redis
4. Worker to Temporal
5. Connector to external system
6. Application to model provider
7. Retrieved content to agent runtime
8. Tenant A data to Tenant B data

## Threats and initial controls

### Broken access control and cross-tenant data access

Risk: a user reads or writes another organization's records by changing an identifier or header.

Initial controls:

- Server-side membership checks
- Organization-scoped queries
- PostgreSQL RLS using the application role
- Transaction-local tenant context
- Tests for cross-tenant reads and writes

### Privilege escalation

Risk: a Viewer grants themselves Owner, or an API key exceeds its scopes.

Initial controls:

- Permission matrix enforced on the server
- Role changes restricted to authorized administrators
- API keys bound to one organization with explicit scopes and expiry
- Audit records for role and key changes

### Credential exposure and insecure API keys

Risk: passwords, refresh tokens, or API keys leak through logs, URLs, or reversible storage.

Initial controls:

- Password hashing with Argon2
- Refresh tokens and API keys stored as hashes
- API key secret shown only at creation
- Secret redaction in logs
- No committed credentials

### Session theft and refresh-token replay

Risk: stolen refresh tokens remain valid indefinitely or can be reused after rotation.

Initial controls:

- Short-lived access tokens
- Refresh-token rotation
- Family revocation on reuse detection
- Logout revocation

### SQL injection

Risk: untrusted input alters queries.

Initial controls:

- SQLAlchemy bound parameters
- No agent-accessible arbitrary SQL
- Input validation with Pydantic

### Cross-site scripting

Risk: untrusted ticket or document content executes in the browser.

Initial controls:

- React default escaping
- No unsanitized HTML rendering of retrieved content
- Secure headers on API responses

### CSRF

Risk: a browser is tricked into authenticated state-changing requests.

Initial controls:

- Bearer access tokens for API calls
- Refresh token rotation
- CORS restricted to the configured web origin
- HttpOnly refresh cookies, SameSite=Lax, and CSRF double-submit tokens for the SPA

### SSRF

Risk: configurable REST connectors fetch internal metadata or loopback services.

Planned controls, required before generic REST is marked complete:

- Protocol allowlist
- Destination validation
- Redirect handling
- Cloud metadata protection
- Private and loopback denial unless deployment policy permits
- Documented DNS rebinding considerations

### Webhook forgery and replay

Risk: forged or replayed events start workflows or duplicate side effects.

Planned controls:

- Signature validation when supported
- Timestamp validation
- Replay protection
- Durable deduplication constraints

### Prompt injection and unauthorized tool execution

Risk: ticket or document text persuades a model to call unauthorized tools or exfiltrate data.

Planned controls:

- Retrieved content treated as untrusted
- Server-side tool authorization independent of model instructions
- Tool allowlists and risk classes
- Human approval for sensitive actions
- Adversarial tests

### Confused deputy and cross-tenant retrieval

Risk: a workflow or agent uses RelayForge credentials to access another tenant or an unapproved resource.

Planned controls:

- Tenant context on every activity
- Resource-scope checks
- Retrieval filters bound to organization and approved collections

### Data exfiltration

Risk: model outputs, logs, or debug interfaces leak secrets or another tenant's data.

Controls:

- Redaction
- Tenant-scoped retrieval
- No default logging of full sensitive prompts
- Permission-aware execution detail views in later phases

### Malicious file uploads

Risk: oversized or unexpected files cause execution or storage abuse.

Planned controls:

- Size and type validation
- Tenant-scoped storage
- No execution of uploaded content

### Denial of service and excessive AI consumption

Risk: unbounded requests, workflow fan-out, or token usage exhaust the system.

Initial and planned controls:

- Request validation
- Rate limiting on authentication endpoints
- Agent budgets
- Organization quotas in later phases

### Dependency vulnerabilities

Planned controls:

- Lockfiles
- CI dependency and secret scanning
- Minimal dependency set

## Residual risks

- RLS does not protect against a compromised application role that can set arbitrary tenant context. Application authorization remains mandatory.
- Audit rows in PostgreSQL are append-oriented by application policy, not tamper-proof against a privileged DBA.
- Simulated local integrations do not prove the security of live provider OAuth implementations.
- Prompt injection cannot be eliminated by prompting. Enforcement must remain outside the model.

## Phase 2 controls added

- Event ingestion is organization-scoped and deduplicated
- Workflow activities set tenant context before reading or writing
- Knowledge retrieval filters by `organization_id`
- Approval decisions require `approvals.decide`
- Approved parameters are hash-bound and revalidated before the simulated write
- Ticket text is treated as untrusted; customer-facing actions still require a human
- Simulated integrations are labeled and are not treated as live customer systems

## Verification focus

- Cross-tenant access blocked
- Role permissions enforced
- Refresh-token rotation and reuse detection
- Application database role cannot bypass RLS
- Secrets absent from repository and default logs
- Duplicate events and duplicate approvals do not duplicate simulated writes
- Unauthorized approval attempts fail closed
- Cross-tenant connector access fails closed
- SSRF, unsafe redirects, and credential forwarding are blocked
- External PostgreSQL access rejects writes and arbitrary SQL
- Secrets are redacted from nested credential payloads
