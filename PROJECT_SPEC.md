# RelayForge

## Enterprise AI Integration, Intelligent Workflow Orchestration, and Customer Deployment Platform

---

# 1. Product purpose

RelayForge is a production-oriented, open-source enterprise platform for Forward Deployed Engineering.

The platform must demonstrate the complete lifecycle of Forward Deployed Engineering:

1. Discover customer requirements.
2. Understand existing operational systems.
3. Identify technical and business constraints.
4. Integrate fragmented enterprise software.
5. Develop customer-specific workflows.
6. Implement reliable AI-powered capabilities.
7. Deploy and operate solutions.
8. Validate measurable business outcomes.
9. Convert customer-specific implementations into reusable platform capabilities.

The software must be cloneable, inspectable, executable, and evaluable by a senior engineer.

This is not a tutorial project.

The platform is not a generic chatbot, superficial LLM wrapper, simple CRUD dashboard, or collection of disconnected microservices.

Prioritize working customer outcomes, engineering correctness, reliability, maintainability, security, and measurable results.

---

# 2. Product vision

RelayForge enables organizations to connect fragmented enterprise systems, automate complex operational workflows, and deploy intelligent AI-assisted solutions across their existing technology stack.

Enterprise information is often distributed across:

- Slack
- Zendesk
- Salesforce
- Google Drive
- GitHub
- PostgreSQL databases
- Internal REST APIs
- CSV spreadsheets
- Legacy operational systems

RelayForge provides a unified integration and execution layer that enables organizations to:

- Connect existing software without replacing it.
- Normalize structured and unstructured data.
- Discover operational events.
- Configure business-specific workflows.
- Execute evidence-backed AI investigations.
- Apply deterministic business rules.
- Request human approval for sensitive operations.
- Execute authorized external actions.
- Monitor reliability, usage, cost, and operational impact.
- Deploy solutions in managed or customer-owned environments.

The same core platform must support multiple customers with fundamentally different business requirements.

Customer-specific implementations should be configuration-driven wherever practical.

Do not create separate applications for each customer.

---

# 3. Product north-star requirements

The completed platform must demonstrate these five primary capabilities:

## Capability A — Enterprise connectivity

Reliably connect, authenticate, retrieve, synchronize, and exchange data with heterogeneous external systems.

## Capability B — Intelligent decision support

Use AI to analyze ambiguous operational information, retrieve evidence, classify issues, recommend actions, and select approved tools.

## Capability C — Reliable execution

Use durable workflows, deterministic business rules, retries, idempotency, failure recovery, and human approvals to execute business processes.

## Capability D — Customer-specific deployment

Configure separate customer environments, business rules, permission structures, integrations, and workflows without duplicating core application logic.

## Capability E — Measurable customer outcomes

Evaluate technical reliability and operational impact using reproducible datasets, baseline comparisons, acceptance tests, and customer implementation reports.

Every major feature must contribute to at least one of these capabilities.

---

# 4. Primary users and personas

Design the platform around the following users.

## Forward Deployed Engineer

Needs to:

- Discover customer requirements.
- Configure integrations.
- Map customer data.
- Build and customize workflows.
- Test business scenarios.
- Diagnose deployment problems.
- Evaluate customer outcomes.

## Customer Administrator

Needs to:

- Manage team members.
- Configure integrations.
- Establish access policies.
- Review usage.
- Manage organization settings.

## Operations Analyst

Needs to:

- Monitor operational workflows.
- Investigate business exceptions.
- Review AI recommendations.
- Perform authorized actions.

## Human Approver

Needs to:

- Review proposed actions.
- Inspect supporting evidence.
- Approve, reject, or request modifications.
- Track approval history.

## Engineering and Security Team

Needs to:

- Review audit trails.
- Monitor infrastructure health.
- Investigate errors.
- Validate access boundaries.
- Manage security policies.
- Evaluate system reliability.

---

# 5. Architectural principles

Follow these principles:

1. Start with a modular monolith and independent workflow workers.
2. Separate control-plane APIs from workflow execution.
3. Separate deterministic business logic from probabilistic AI behavior.
4. Treat external systems as unreliable.
5. Treat retrieved content as untrusted.
6. Validate every authorization decision on the server.
7. Design for at-least-once event delivery.
8. Make repeated execution safe where external systems permit it.
9. Prefer explicit workflows over unconstrained autonomous agents.
10. Keep customer-specific configuration outside reusable core modules.
11. Make every significant operational decision observable.
12. Establish clear boundaries between simulated and verified real integrations.
13. Build the smallest working vertical slice before expanding horizontally.

Do not introduce Kafka, Kubernetes, service meshes, additional databases, or unnecessary microservices merely to increase architectural complexity.

Only introduce infrastructure when a demonstrated requirement justifies it.

---

# 6. Technology stack

Use stable, mutually compatible dependency versions.

Verify current interfaces against official documentation whenever necessary.

## Frontend

- React
- TypeScript with strict mode
- Vite
- Tailwind CSS
- shadcn/ui
- TanStack Query
- React Hook Form
- Zod
- React Flow
- Recharts
- React Router

## Backend

- Python 3.12 or another supported compatible Python version
- FastAPI
- Pydantic
- SQLAlchemy 2.x
- Alembic
- PostgreSQL
- pgvector
- Redis

## AI engineering

- OpenAI API
- Anthropic API
- Provider abstraction layer
- Structured outputs
- Tool calling
- Retrieval-augmented generation
- Hybrid retrieval
- LangGraph where genuinely useful
- Deterministic mock model provider
- Evaluation framework

## Workflow orchestration

- Temporal
- Temporal Python SDK
- Durable workflows
- Activities
- Signals
- Queries
- Retry policies
- Human approval gates

## Infrastructure

- Docker
- Docker Compose
- AWS ECS Fargate
- Amazon RDS
- Amazon S3
- AWS Secrets Manager
- Application Load Balancer
- Terraform
- GitHub Actions

## Observability

- OpenTelemetry
- Prometheus
- Grafana
- Structured JSON logs

## Testing and quality

- Pytest
- Testcontainers
- Ruff
- mypy or Pyright
- Vitest
- React Testing Library
- Playwright
- k6
- ESLint
- Prettier

Prefer native SDK capabilities before adding additional frameworks.

For example, do not use LangGraph when a simple typed tool-execution loop inside a Temporal activity is sufficient.

---

# 7. Repository structure

Create a monorepo approximately organized as follows:

    RelayForge/
    ├── apps/
    │   ├── web/
    │   ├── api/
    │   └── worker/
    ├── packages/
    │   ├── domain/
    │   ├── connectors/
    │   ├── agents/
    │   ├── retrieval/
    │   ├── workflows/
    │   ├── policies/
    │   ├── evaluations/
    │   └── shared/
    ├── customers/
    │   ├── saas-support/
    │   ├── logistics/
    │   └── construction/
    ├── simulations/
    │   ├── support-api/
    │   ├── tracking-api/
    │   ├── crm-api/
    │   └── fixtures/
    ├── infrastructure/
    │   ├── terraform/
    │   │   ├── modules/
    │   │   └── environments/
    │   ├── docker/
    │   └── monitoring/
    ├── evaluations/
    │   ├── datasets/
    │   ├── runners/
    │   ├── baselines/
    │   └── reports/
    ├── tests/
    │   ├── integration/
    │   ├── security/
    │   ├── contracts/
    │   ├── e2e/
    │   └── performance/
    ├── docs/
    │   ├── architecture/
    │   ├── adr/
    │   ├── api/
    │   ├── security/
    │   ├── runbooks/
    │   ├── customer-discovery/
    │   ├── customer-onboarding/
    │   └── case-studies/
    ├── scripts/
    ├── .github/workflows/
    ├── PRODUCT_REQUIREMENTS.md
    ├── ARCHITECTURE.md
    ├── IMPLEMENTATION_PLAN.md
    ├── ACCEPTANCE_CRITERIA.md
    ├── PROGRESS.md
    ├── SECURITY.md
    ├── CONTRIBUTING.md
    ├── README.md
    ├── LICENSE
    ├── docker-compose.yml
    ├── Makefile
    └── .env.example

This structure is a starting point, not an instruction to create empty packages.

Only create modules when implementing meaningful functionality.

Configure proper Python package imports and workspace dependency management rather than relying on fragile relative paths.

---

# 8. Customer discovery and implementation framework

Customer implementation is a first-class product capability.

For every customer implementation, create a version-controlled customer package containing:

- Customer profile.
- Business problem.
- Stakeholder personas.
- Existing operational workflow.
- Baseline measurement methodology.
- Integration inventory.
- Data mapping.
- Security requirements.
- Business rules.
- Workflow definitions.
- Acceptance criteria.
- Deployment configuration.
- Evaluation dataset.
- Implementation decisions.
- Operational runbook.

Create reusable discovery templates with questions such as:

- Which operational problems consume the most employee time?
- Which systems contain the necessary information?
- Which decisions are deterministic?
- Which decisions require human judgment?
- Which external actions are sensitive?
- What permissions exist today?
- What happens when external systems fail?
- What constitutes a successful outcome?
- How will the customer measure improvement?

Distinguish customer requirements from engineering assumptions.

For synthetic customer scenarios, explicitly document that discovery requirements are hypothetical.

Do not invent customer interviews or real customer feedback.

---

# 9. Initial vertical slice

Before building a broad platform, implement a complete SaaS support investigation workflow.

The initial vertical slice must demonstrate:

1. An authenticated organization receives a support ticket event.
2. RelayForge validates and deduplicates the event.
3. A Temporal workflow starts.
4. The workflow retrieves customer context.
5. The workflow retrieves relevant knowledge documents.
6. An AI provider generates a structured recommendation.
7. The recommendation includes supporting evidence.
8. Sensitive actions enter a human approval queue.
9. An authorized user approves or rejects the action.
10. The workflow safely performs the approved action using a connector.
11. The execution history displays every step.
12. Evaluation and operational metrics are recorded.

Start with deterministic simulated external systems and a mock AI provider.

Then replace individual simulated components with verified live integrations.

The entire vertical slice must run locally without requiring paid cloud services or external API subscriptions.

Do not build a general-purpose drag-and-drop workflow editor before this vertical slice works.

---

# 10. Multi-tenant identity and access management

Implement secure multi-tenancy from the beginning.

Core entities include:

- Organization
- User
- Membership
- Role
- Permission
- Session
- APIKey
- Integration
- CredentialReference
- DataSource
- Document
- DocumentVersion
- DocumentChunk
- Event
- WorkflowDefinition
- WorkflowVersion
- WorkflowExecution
- StepExecution
- AgentExecution
- ToolInvocation
- ApprovalRequest
- AuditRecord
- Policy
- EvaluationDataset
- EvaluationRun
- UsageRecord
- DeploymentConfiguration

Requirements:

- Organization-scoped authorization.
- Secure authentication.
- Short-lived access tokens.
- Refresh-token rotation and revocation.
- Organization switching.
- Role-based access control.
- Service-account support.
- API keys with limited scopes.
- API key expiration and rotation.
- Tenant-scoped background execution.
- Tenant-scoped object storage.
- Tenant-scoped vector retrieval.
- Tenant-scoped caching.

Organizational roles:

- Owner
- Administrator
- Workflow Developer
- Operator
- Approver
- Viewer

Document a permission matrix.

Implement PostgreSQL row-level security for sensitive tenant-owned tables as defense in depth.

Ensure connection pooling cannot accidentally retain tenant context between requests.

Use transaction-local tenant context and appropriate database roles. Do not let the application account silently bypass intended row-level security policies.

Test access using realistic application database credentials.

For authentication, prefer established implementations and libraries rather than implementing custom cryptographic primitives.

---

# 11. Connector SDK and enterprise integration engine

Create a reusable connector framework.

Each connector should advertise supported capabilities.

Potential capabilities:

- Authentication
- Connection validation
- Resource discovery
- Read operations
- Incremental synchronization
- Webhook subscriptions
- Write operations
- Health checks
- Credential refresh

Use typed interfaces and validated configuration schemas.

Support these connector implementations.

## Priority 1 — Required

- Generic REST API
- PostgreSQL
- CSV
- Slack
- GitHub

## Priority 2 — After core validation

- Zendesk
- Google Drive
- Salesforce

Do not mark a connector complete if only its configuration screen exists.

For every connector, implement relevant features such as:

- Authentication.
- Pagination.
- Rate limiting.
- Retry behavior.
- Exponential backoff with jitter.
- Request timeouts.
- Credential refresh.
- Schema validation.
- Synchronization checkpoints.
- Incremental data retrieval.
- Health reporting.
- Error classification.

Differentiate transient, permanent, and authentication-related errors.

For inbound webhooks, implement:

- Signature validation when supported.
- Timestamp validation.
- Replay protection.
- Event deduplication.
- Durable event persistence.
- Asynchronous processing.
- Failed-event recovery.

For outbound actions, implement:

- Stable idempotency keys.
- Action execution records.
- Response validation.
- Provider-specific error handling.
- Reconciliation when execution outcome is uncertain.

Implement SSRF protections for configurable REST integrations:

- Restrict allowed protocols.
- Validate destinations.
- Handle redirects safely.
- Protect cloud metadata endpoints.
- Protect private and loopback addresses unless explicitly permitted by a deployment policy.
- Document DNS rebinding considerations.

Create connector contract tests using deterministic mock services.

At least one external read integration and one authorized external write operation should eventually be verified against a real provider.

Record the evidence and configuration used for verification.

---

# 12. Event ingestion architecture

Create an event-driven integration model without introducing unnecessary messaging infrastructure.

Each normalized event should contain:

- Event identifier.
- Organization identifier.
- Source integration.
- Event type.
- Schema version.
- Source event identifier.
- Created timestamp.
- Received timestamp.
- Correlation identifier.
- Causation identifier where applicable.
- Validated payload.

Implement:

- Unique constraints for deduplication.
- Durable event storage.
- Event processing state.
- Retry and replay.
- Dead-letter handling.
- Event inspection interface.

Prevent the failure case where an incoming webhook is acknowledged but the corresponding workflow is never scheduled.

Use a transactional outbox or an equivalent recoverable handoff between PostgreSQL event persistence and Temporal workflow scheduling.

Document delivery guarantees and recovery behavior.

Do not claim exactly-once distributed execution.

---

# 13. Data integration and normalization

Build a reusable pipeline:

External source → Extract → Validate → Normalize → Persist → Index → Retrieve.

Support:

- Structured JSON.
- CSV.
- PostgreSQL records.
- Plain text.
- Markdown.
- PDF text extraction.
- External API responses.

Implement:

- Schema validation.
- Customer-specific field mapping.
- Type coercion.
- Missing-field handling.
- Deduplication.
- Record provenance.
- Data lineage.
- Synchronization checkpoints.
- Version tracking.
- Ingestion error reporting.

Provide configuration-based field mappings.

For example, one customer may identify a shipment using shipment_id, while another uses tracking_number.

Both should map to an appropriate normalized domain representation without modifying shared connector internals.

Do not force unrelated business domains into one artificial universal schema.

Use common transport envelopes and domain-specific data models.

---

# 14. Enterprise knowledge and RAG subsystem

Create a production-oriented knowledge retrieval system.

Requirements:

- Document ingestion.
- Document versions.
- Content hashing.
- Deduplication.
- Configurable chunking.
- Metadata extraction.
- Embedding generation.
- PostgreSQL full-text search.
- pgvector similarity search.
- Hybrid retrieval.
- Optional reranking.
- Source attribution.
- Metadata filtering.
- Tenant and document access constraints.

Record:

- Source integration.
- Source document identifier.
- Source URL where available.
- Document version.
- Ingestion timestamp.
- Embedding model version.
- Chunk references.

Ensure retrieval permissions reflect the access model of the application.

Where source-level ACL synchronization is not implemented, restrict ingestion to explicitly approved knowledge collections and document the limitation.

Never claim permission-aware enterprise retrieval if only metadata filtering has been implemented.

Provide a retrieval playground for testing:

- Keyword search.
- Semantic search.
- Hybrid search.
- Answer generation.
- Citation accuracy.

Support deletion and reindexing of documents.

Define a data retention policy.

---

# 15. AI model abstraction

Create a consistent model-provider interface supporting:

- Structured generation.
- Tool calling.
- Embedding generation where applicable.
- Usage metadata.
- Timeouts.
- Error normalization.

Implement:

- OpenAI provider.
- Anthropic provider.
- Deterministic mock provider.

Allow organizations or environments to configure approved models.

Validate model outputs against typed schemas.

Track:

- Model identifier.
- Request duration.
- Prompt and completion token usage.
- Estimated cost.
- Retry count.
- Error category.
- Prompt version.
- Relevant execution identifier.

Prevent unrestricted model switching by unprivileged users.

Store model credentials securely.

Do not log full sensitive prompts by default.

Support redacted debugging for authorized operators.

Do not assume model providers have identical tool-calling semantics or structured-output support.

Create provider contract tests.

---

# 16. AI agent execution framework

Build a bounded agent runtime.

Agents may:

- Retrieve approved business information.
- Search knowledge collections.
- Inspect operational records.
- Classify issues.
- Generate structured recommendations.
- Select approved tools.
- Request additional information.
- Escalate uncertainty.

Agents must not:

- Execute unrestricted shell commands.
- Execute arbitrary SQL.
- Access arbitrary external URLs.
- Grant themselves permissions.
- Override application policies.
- Execute sensitive actions without required approval.
- Run indefinitely.

Every agent execution must have:

- Maximum iteration count.
- Maximum duration.
- Token budget.
- Tool-call budget.
- Organization context.
- User or service-account context.
- Allowed tool set.
- Execution policy.
- Structured output schema.

Build a typed tool registry.

Example tools:

- SearchKnowledgeBase
- RetrieveCustomerRecord
- RetrieveSupportTicket
- SearchGitHubIssues
- RetrieveIncidentRecord
- RetrieveShipmentStatus
- RetrieveApprovedDatabaseRecord
- DraftCustomerResponse
- RequestHumanApproval
- SendSlackNotification
- CreateWorkOrder

Separate read tools, recommendation tools, and side-effecting tools.

Use explicit tool risk classifications.

The application must validate and authorize every invocation independently of the model's instructions.

---

# 17. Policy engine and AI security

Create a deterministic policy enforcement layer responsible for validating:

- Organization permissions.
- User permissions.
- Workflow permissions.
- Tool risk level.
- Allowed resources.
- Approval requirements.
- Execution limits.
- Data-access boundaries.
- External destination restrictions.

Example policy:

A logistics operator may retrieve shipment records, but changing shipment status requires supervisor approval.

Policies must be applied server-side and during background execution.

Treat external documents, tickets, web pages, and tool responses as untrusted data.

Implement protections against:

- Direct prompt injection.
- Indirect document-based prompt injection.
- Unauthorized tool invocation.
- Confused-deputy behavior.
- Cross-tenant information retrieval.
- Credential disclosure.
- Sensitive data exfiltration.
- Manipulated approval requests.

Do not rely solely on prompting as a security boundary.

Include adversarial tests that attempt to persuade the model to invoke unauthorized tools.

---

# 18. Durable workflow execution

Use Temporal as the authoritative durable orchestration engine.

Workflow definitions should support:

- Manual triggers.
- Webhook triggers.
- Scheduled triggers.
- Data retrieval.
- Deterministic transformations.
- AI agent execution.
- Conditional branching.
- Human approval.
- External actions.
- Notifications.
- Delays.
- Failure handling.
- Cancellation.

Use a versioned JSON or YAML workflow schema.

A conceptual workflow could contain:

    workflow_id: support-investigation
    version: 1
    trigger:
      type: webhook
      event_type: support.ticket.created
    steps:
      - id: retrieve_context
        type: connector.read
        connector: support
        operation: get_ticket
      - id: retrieve_evidence
        type: knowledge.search
      - id: investigate
        type: agent.execute
        agent: support-triage
      - id: approve_response
        type: human.approval
        policy: external-communication
      - id: update_ticket
        type: connector.action
        operation: add_response

This is a conceptual example. Define and validate the actual schema during implementation.

Workflow requirements:

- Draft and published states.
- Immutable published versions.
- Schema validation.
- Execution history.
- Step-level status.
- Configurable timeouts.
- Retries.
- Cancellation.
- Approval signals.
- Recovery after worker termination.
- Failed execution inspection.
- Explicit rerun behavior.

Use Temporal's replay and workflow APIs correctly.

Keep nondeterministic operations outside workflow code.

Apply versioning when workflow code changes could break existing execution histories.

Handle long-running workflows and history growth appropriately.

Do not implement arbitrary code execution through workflow configuration.

---

# 19. External action reliability and idempotency

External writes may succeed even when their HTTP responses are lost.

Design for uncertain execution outcomes.

For each external action:

- Generate a stable logical action identifier.
- Persist an execution record.
- Use provider-supported idempotency keys when available.
- Validate the response.
- Record the external resource identifier.
- Reconcile uncertain results before retrying where possible.

When external systems do not support safe idempotency, require reconciliation or operator intervention instead of blindly retrying sensitive actions.

Implement compensation hooks only when the business operation supports meaningful compensation.

Do not describe compensation as a universal rollback guarantee.

Test:

- Duplicate webhook delivery.
- Activity retries.
- Worker termination during execution.
- Timeout after external success.
- Repeated approval signals.
- Partial external service failure.

---

# 20. Human approval system

Sensitive operations must be explicitly reviewable.

An approval request must include:

- Organization.
- Requesting workflow.
- Requested action.
- Action risk classification.
- Target resource.
- Exact action parameters.
- Supporting evidence.
- AI-generated explanation.
- Required approver permissions.
- Expiration timestamp.
- Current status.

Support:

- Approve.
- Reject.
- Request changes.
- Comment.
- Expire.
- Cancel.

Approval authorization must be verified when the decision is submitted.

Approved action parameters must be immutable or version-bound.

Modifying those parameters invalidates the previous approval.

Before executing an approved action, revalidate:

- Approval validity.
- Organization permissions.
- Action policy.
- Resource scope.
- Action parameters.
- Expiration state.

Use Temporal signals to resume paused workflows.

Handle concurrent approval and rejection attempts consistently.

Ensure repeated approval submissions cannot duplicate external side effects.

---

# 21. Customer implementation A — Technical support operations

Create a fictional SaaS company named Northstar Software.

Business problem:

Support agents spend substantial time investigating technical issues across customer records, technical documentation, internal incident systems, and communication channels.

## Required integrations

- Zendesk or simulated support API.
- GitHub.
- Slack.
- Internal knowledge base.
- Customer records API.

## Workflow

1. Receive a support ticket event.
2. Validate and deduplicate the event.
3. Retrieve ticket and customer context.
4. Determine issue classification.
5. Identify urgency using customer business rules.
6. Retrieve relevant technical documentation.
7. Search related GitHub issues or incident records.
8. Generate an evidence-backed investigation summary.
9. Recommend a resolution.
10. Escalate uncertain or high-risk cases.
11. Draft a customer response.
12. Request authorized human approval.
13. Execute the approved response action.
14. Record the workflow outcome.
15. Record evaluation and operational metrics.

## Dataset

Create at least 30 realistic support scenarios, including:

- Authentication problems.
- API errors.
- Rate limiting.
- Configuration mistakes.
- Subscription or access issues.
- Known outages.
- Missing information.
- Ambiguous user requests.
- Conflicting documentation.
- Malicious instructions embedded in a ticket.

Include expected classifications, relevant evidence, acceptable actions, and escalation requirements.

## Deliverables

- Customer profile.
- Workflow configuration.
- Integration configuration.
- Business rule definitions.
- Evaluation dataset.
- Acceptance tests.
- Demo script.
- Implementation guide.
- Synthetic operational baseline.

---

# 22. Customer implementation B — Logistics operations

Create a fictional logistics company named Meridian Logistics.

Business problem:

Operations employees manually investigate shipment delays across order databases, carrier tracking APIs, spreadsheets, and customer communications.

## Required integrations

- PostgreSQL order database.
- Simulated carrier tracking API.
- Slack.
- Customer information API.
- CSV shipment reports.

## Workflow

1. Receive a delayed shipment event.
2. Retrieve order information.
3. Retrieve carrier tracking information.
4. Validate shipment identifiers.
5. Retrieve customer service-level requirements.
6. Apply deterministic delay classification rules.
7. Investigate missing or conflicting information.
8. Generate a recommended resolution.
9. Identify whether customer notification is needed.
10. Request approval where required.
11. Notify the appropriate operations team.
12. Update the shipment incident record.
13. Record the workflow outcome.

## Example business policies

- Delays over 24 hours must be reviewed.
- High-priority customer incidents require escalation.
- Missing tracking information requires investigation.
- Carrier API unavailability triggers retry and degraded-operation behavior.
- Customer-facing communication requires approval.

## Dataset

Create at least 30 logistics cases:

- Delayed shipment.
- Missing tracking data.
- Invalid tracking reference.
- Conflicting shipment records.
- API rate limit.
- Carrier API timeout.
- Duplicate event.
- High-priority shipment.
- Successful delivery with delayed status synchronization.
- Approval rejection.

## Requirements

Demonstrate that the same core engine used by Northstar Software supports Meridian Logistics through reusable connectors, configurable policies, and customer-specific workflows.

Do not fork core application code for this implementation.

---

# 23. Customer implementation C — Construction operations

Create a fictional construction company named Summit Construction.

Treat this as an expansion implementation after the first two customers are reliable.

Business problem:

Project managers manually consolidate daily reports across multiple construction sites.

## Data sources

- Daily site reports.
- Equipment inventory.
- Work-order database.
- Material delivery records.
- Project schedules.

## Workflow

1. Ingest daily operational reports.
2. Validate and normalize reporting data.
3. Identify missing reports.
4. Detect overdue work orders.
5. Identify equipment availability issues.
6. Flag material delivery discrepancies.
7. Generate an evidence-backed operational summary.
8. Notify responsible project managers.
9. Request approval for new work orders.
10. Record operational outcomes.

Use the same integration, workflow, approval, policy, and evaluation infrastructure.

Create a realistic synthetic dataset representing multiple construction sites.

Do not represent this fictional implementation as a real customer engagement.

---

# 24. Frontend product design

Create a polished, coherent enterprise application.

Visual direction:

- Professional enterprise SaaS aesthetic.
- Desktop-first responsive layout.
- Compact, readable information density.
- Neutral slate or gray color palette.
- Restrained primary accent color.
- Light and dark themes.
- Clear navigation.
- Consistent typography.
- Accessible contrast.
- Thoughtful empty and error states.

Avoid:

- Excessive gradients.
- Decorative badges.
- Generic oversized hero sections.
- Fake charts.
- Fake activity feeds.
- Nonfunctional controls.
- Hardcoded production statistics.
- Direct visual copying of existing proprietary products.

Use Lucide icons and accessible UI primitives.

## Main application shell

Provide:

- Collapsible sidebar.
- Organization switcher.
- Environment indicator.
- Breadcrumb navigation.
- Notification center.
- User settings.

## Page A — Operations overview

Display real backend-derived information:

- Total workflow executions.
- Successful and failed executions.
- Pending approvals.
- Integration health.
- Recent events.
- AI usage.
- Estimated execution cost.
- Evaluation summary.
- Operational impact indicators.

Explicitly label simulated data in demo environments.

## Page B — Integrations

Features:

- Connector catalog.
- Connector capability descriptions.
- Connection configuration.
- Authentication setup.
- Connection test.
- Synchronization status.
- Errors.
- Last successful sync.
- Disable and disconnect controls.

## Page C — Data sources and knowledge

Features:

- Data source inventory.
- Ingestion jobs.
- Document and record counts.
- Source metadata.
- Document search.
- Retrieval playground.
- Citation inspection.
- Reindexing and deletion.

## Page D — Workflows

Features:

- Workflow list.
- Draft and published states.
- Version history.
- Workflow graph visualization.
- Validated configuration editor.
- Publish controls.
- Manual execution.
- Trigger configuration.
- Execution history.

Use React Flow to visualize the actual workflow definition.

A visual editing experience may be added after the declarative workflow engine is stable.

## Page E — Execution detail

Show:

- Workflow name and version.
- Execution status.
- Correlation identifier.
- Step timeline.
- Retry attempts.
- Relevant input and output summaries.
- Tool invocations.
- AI evidence.
- Human approval state.
- Errors.
- Cancellation and permitted rerun controls.

Ensure sensitive values are redacted according to permissions.

## Page F — Approval inbox

Show:

- Pending requests.
- Proposed actions.
- Action risk.
- Supporting evidence.
- Requesting workflow.
- Expiration time.
- Approval history.
- Approve and reject controls.
- Comment and request-change controls.

## Page G — Agent playground

Allow authorized engineers to:

- Configure test inputs.
- Choose approved agents.
- Inspect retrieved evidence.
- Review tool calls.
- Examine structured output.
- Compare model behavior.
- Observe token usage and estimated cost.

The playground must obey the same policy engine as normal execution.

Default to read-only tools unless explicitly configured and authorized.

## Page H — Evaluations

Show:

- Evaluation datasets.
- Evaluation runs.
- Model comparisons.
- Classification accuracy.
- Tool selection accuracy.
- Citation quality.
- Task completion.
- Latency.
- Estimated cost.
- Failed test cases.
- Regression comparisons.

## Page I — Customer environments

Show:

- Customer implementation profiles.
- Configured integrations.
- Workflow versions.
- Deployment status.
- Business rules.
- Acceptance test results.
- Environment-specific configuration.

## Page J — Administration

Show:

- Team management.
- Roles and permissions.
- Organization settings.
- API keys.
- Resource quotas.
- Audit logs.
- Security policies.
- Usage limits.

All application pages must use appropriate API data, authorization, loading states, pagination, validation, and error handling.

---

# 25. API design

Provide consistent REST APIs with versioned routes.

Suggested API groups:

- /api/v1/auth
- /api/v1/organizations
- /api/v1/memberships
- /api/v1/integrations
- /api/v1/data-sources
- /api/v1/documents
- /api/v1/events
- /api/v1/workflows
- /api/v1/executions
- /api/v1/approvals
- /api/v1/agents
- /api/v1/evaluations
- /api/v1/usage
- /api/v1/audit
- /api/v1/customer-environments
- /health
- /ready
- /metrics

Requirements:

- Typed request and response models.
- Consistent error responses.
- Appropriate HTTP status codes.
- Pagination.
- Filtering.
- Sorting.
- Request identifiers.
- Idempotency where necessary.
- OpenAPI documentation.
- Authentication and authorization.
- API contract tests.

Use generated or validated frontend API types where practical.

Avoid maintaining incompatible backend and frontend schemas manually.

---

# 26. AI evaluation and benchmarking framework

Build a reproducible evaluation framework.

Distinguish:

- Unit tests.
- Deterministic mock model tests.
- Live model evaluations.
- Workflow acceptance tests.
- Business outcome measurements.

## Evaluation categories

- Classification accuracy.
- Structured output validity.
- Tool selection accuracy.
- Appropriate escalation.
- Task completion.
- Citation correctness.
- Evidence quality.
- Unauthorized action prevention.
- Prompt-injection resistance.
- Cost per successful execution.
- Time to successful execution.

## Dataset requirements

Create at least 60 initial scenarios across SaaS support and logistics.

Include normal, ambiguous, adversarial, and failure cases.

Use independently defined expected outcomes.

Do not define success solely according to the generated model output.

## Baselines

Where applicable, compare:

- Simple deterministic rules.
- Basic LLM without retrieval.
- LLM with retrieval.
- Policy-controlled agent with approved tools.

Measure whether additional complexity actually improves results.

If a simple baseline is better for a particular task, document the result rather than forcing AI into the workflow.

## Evaluation execution

Support:

- Model selection.
- Dataset selection.
- Prompt version selection.
- Repeated runs.
- Per-case reports.
- Aggregate reports.
- Regression comparisons.
- Estimated cost reporting.
- Failed-example inspection.

Prefer deterministic grading.

Use human review or LLM-assisted judging only for subjective categories, with documented limitations.

Track model and prompt versions.

Never present synthetic test accuracy as verified customer impact.

---

# 27. Business value measurement

Create an operational impact framework.

Track:

- Time from event ingestion to workflow completion.
- Human approval waiting time.
- Automated steps completed.
- Manual interventions.
- Successful external actions.
- Failed or escalated cases.
- Estimated manual handling time.
- Estimated time saved.
- Cost per execution.

Define baseline measurement methods.

Example:

Estimated time saved equals the documented manual baseline minus measured automated processing time and human intervention time.

Clearly distinguish:

- Measured system metrics.
- Synthetic workload results.
- Estimated business value.
- Verified customer business outcomes.

Provide reproducible calculations.

Never hardcode attractive metrics such as 60% efficiency improvements or 99.9% reliability.

Those may be targets, not claimed achievements.

---

# 28. Security engineering

Create a formal threat model before introducing sensitive integrations.

Cover:

- Broken access control.
- Cross-tenant data access.
- Privilege escalation.
- Credential exposure.
- Insecure API keys.
- SQL injection.
- Cross-site scripting.
- SSRF.
- Webhook forgery.
- Replay attacks.
- Prompt injection.
- Unauthorized tool execution.
- Data exfiltration.
- Malicious file uploads.
- Denial of service.
- Excessive AI consumption.
- Dependency vulnerabilities.

Implement relevant controls:

- Typed request validation.
- Parameterized database operations.
- Secure session management.
- Least-privilege access.
- Secret redaction.
- Request limits.
- Rate limiting.
- Resource quotas.
- CSRF protections where necessary.
- CORS restrictions.
- Secure HTTP headers.
- File size and type validation.
- Webhook signature verification.
- Tenant isolation.
- AI tool authorization.
- Human approval.
- Audit records.
- Dependency scanning.
- Secret scanning.

Protect data from accidental exposure in:

- Application logs.
- Workflow execution metadata.
- Temporal activity payloads.
- Error responses.
- Evaluation reports.
- Debug interfaces.
- Object storage.

Minimize sensitive payloads sent to workflow histories.

Document encryption, retention, and deletion strategies.

Do not claim SOC 2, HIPAA, GDPR, or other compliance certification.

---

# 29. Auditability

Create an append-oriented audit log covering significant events.

Examples:

- Authentication events.
- Role changes.
- Integration configuration changes.
- Credential rotations.
- Workflow publication.
- Workflow initiation.
- Tool invocation.
- Approval decisions.
- External action execution.
- Policy changes.
- Data access events where appropriate.

Audit records should include:

- Actor.
- Organization.
- Action.
- Resource.
- Timestamp.
- Correlation identifier.
- Relevant redacted metadata.
- Outcome.

Restrict modification and deletion permissions.

Do not claim that an application-controlled database audit table is immutable or tamper-proof against privileged infrastructure administrators.

Document the actual guarantees.

---

# 30. Observability and reliability

Instrument the system using OpenTelemetry.

Track:

- API request rates.
- API error rates.
- Request latency percentiles.
- Workflow execution rates.
- Workflow completion rates.
- Failed executions.
- Activity retry counts.
- External API latency.
- External API errors.
- Synchronization lag.
- Approval waiting time.
- AI execution duration.
- Token usage.
- Estimated AI execution cost.

Propagate correlation identifiers across:

- HTTP requests.
- Events.
- Workflow executions.
- Activities.
- Agent executions.
- Connector requests.

Provide:

- Structured logs.
- Distributed traces.
- Prometheus metrics.
- Grafana dashboards.
- Liveness checks.
- Readiness checks.
- Example alerts.
- Operational runbooks.

Avoid high-cardinality metric labels, including uncontrolled user identifiers and execution identifiers.

Separate operational monitoring from customer-facing business analytics.

Define reasonable performance and reliability targets and measure actual outcomes.

---

# 31. Failure simulation and recovery

Implement a deterministic failure simulation environment.

Mock services must be capable of simulating:

- Slow responses.
- Rate limits.
- Authentication failures.
- Malformed payloads.
- Temporary service unavailability.
- Permanent request failures.
- Successful writes followed by timeouts.
- Duplicate webhook delivery.
- Missing customer data.

Demonstrate recovery from:

- Workflow worker restart.
- API service restart.
- External service outage.
- Model-provider outage.
- Invalid model-generated output.
- Credential expiration.
- Duplicate events.
- Rejected approvals.

Create repeatable fault-injection tests.

For each scenario, document:

- Expected behavior.
- Observed behavior.
- Recovery mechanism.
- Remaining limitations.

Do not silently discard failed business events.

---

# 32. Local development environment

Provide a complete Docker Compose environment containing:

- PostgreSQL with pgvector.
- Redis.
- Temporal local environment.
- Temporal UI.
- FastAPI service.
- Workflow worker.
- React frontend.
- Simulated enterprise services.
- Optional monitoring services.

Use health checks and readiness-aware startup ordering.

Provide automated database migrations and reversible, clearly scoped demo-data seeding.

Support commands similar to:

    make setup
    make dev
    make seed
    make test
    make lint
    make evaluate
    make demo
    make logs
    make down

Ensure commands are implemented rather than merely documented.

The local demo must not require paid model credentials.

Provide an optional live-integration mode with documented environment variables.

Include complete .env.example configuration.

Prevent development credentials from being used silently in production.

---

# 33. Cloud infrastructure

Create modular Terraform infrastructure for an AWS deployment.

Include:

- VPC.
- Public and private subnets as appropriate.
- Security groups.
- ECS Fargate services.
- Application Load Balancer.
- RDS PostgreSQL.
- S3.
- AWS Secrets Manager.
- IAM service roles.
- CloudWatch integration.
- Infrastructure outputs.

Document:

- Network security.
- Secret distribution.
- Environment configuration.
- Database migration deployment.
- Backup and restore.
- Scaling strategy.
- Rolling deployment.
- Recovery procedures.
- Estimated operating costs.
- Infrastructure teardown.

Define a deliberate production Temporal strategy.

Options may include a managed Temporal service or a properly configured self-hosted deployment.

Never treat a local development Temporal server as production-ready infrastructure.

Do not automatically provision paid AWS resources.

Terraform planning and validation should be supported independently of applying infrastructure.

---

# 34. Customer-owned deployment

Prepare RelayForge for two deployment models.

## Managed deployment

Multiple organizations operate within a centrally managed environment with application-level tenant isolation and policy enforcement.

## Customer-owned deployment

A dedicated RelayForge installation runs within a customer's infrastructure and approved network boundaries.

Document:

- Deployment prerequisites.
- Required credentials.
- Integration permissions.
- Network access.
- Organization bootstrap.
- Customer-specific environment variables.
- Data isolation.
- Encryption.
- Upgrade procedures.
- Backup and recovery.
- Observability.
- Deployment validation.
- Customer offboarding.

Use reusable infrastructure modules and configuration files.

Do not promise deployment portability beyond the environments actually implemented and tested.

---

# 35. Continuous integration and delivery

Implement GitHub Actions pipelines for:

- Python formatting.
- Python linting.
- Python type checking.
- Frontend linting.
- Frontend type checking.
- Backend unit tests.
- Integration tests.
- Frontend tests.
- Selected end-to-end tests.
- Security checks.
- Secret scanning.
- Dependency scanning.
- Docker builds.
- Terraform formatting.
- Terraform validation.
- Database migration verification.
- Mock-provider AI evaluation regressions.

Use reproducible dependency lockfiles.

Cache dependencies safely.

Track build failures accurately.

Production deployment must require explicit authorization and appropriate credentials.

Do not disable failing tests or suppress meaningful errors to obtain a passing pipeline.

---

# 36. Testing strategy

Create comprehensive tests focused on meaningful behavior rather than arbitrary coverage percentages.

## Unit tests

Cover:

- Business rules.
- Workflow configuration validation.
- Data mappings.
- Policy decisions.
- Authorization.
- Agent output validation.
- Connector error handling.
- Cost calculations.

## Integration tests

Cover:

- Database operations.
- Tenant isolation.
- Event ingestion.
- Outbox recovery.
- Workflow execution.
- Connector authentication.
- Retry behavior.
- Human approval.
- Data retrieval.
- External action reconciliation.

Use real local infrastructure through Testcontainers or equivalent reproducible services where appropriate.

## Security tests

Cover:

- Cross-tenant reads.
- Cross-tenant writes.
- Unauthorized approval.
- Privilege escalation.
- Unauthorized agent tool invocation.
- Prompt injection.
- Webhook forgery.
- Replay attacks.
- SSRF.
- Credential redaction.

## End-to-end tests

Cover:

- Login.
- Organization switching.
- Integration configuration.
- Workflow publication.
- Event-triggered execution.
- AI recommendation.
- Human approval.
- External side effect.
- Execution history.
- Evaluation report.

## Performance tests

Use k6 to benchmark:

- Dashboard API.
- Event ingestion.
- Workflow submission.
- Concurrent organization activity.
- Read-heavy endpoints.

Record:

- Environment.
- Hardware.
- Dataset size.
- Concurrency.
- Request duration.
- Throughput.
- p50 latency.
- p95 latency.
- p99 latency.
- Error rate.

Do not fabricate benchmark data.

Clearly distinguish local load tests from production-scale validation.

---

# 37. Documentation and engineering communication

Documentation must be a major project deliverable.

## Architecture documentation

Include:

- System context diagram.
- Container diagram.
- Component boundaries.
- Database model.
- Data ingestion sequence.
- Workflow execution sequence.
- AI tool authorization sequence.
- Approval sequence.
- External action reliability model.
- Deployment architecture.
- Tenant isolation model.

Use Mermaid diagrams where appropriate.

## Architecture decision records

Document decisions concerning:

- Modular monolith versus microservices.
- Temporal versus a custom queue.
- PostgreSQL and pgvector versus additional databases.
- Declarative workflows versus unrestricted agents.
- AI provider abstraction.
- Customer-specific configuration.
- Reliable event delivery.
- Approval policies.
- Tenant isolation.
- Deployment models.

Each ADR should contain:

- Context.
- Decision.
- Alternatives considered.
- Benefits.
- Trade-offs.
- Consequences.

## Operational runbooks

Create runbooks for:

- Failed workflows.
- Worker restart.
- External API outages.
- Credential expiration.
- Database connectivity issues.
- Model-provider failure.
- Approval backlog.
- Event replay.
- Data ingestion failure.
- Tenant access incident.
- Deployment rollback.

## Customer implementation documentation

For each customer:

- Business requirements.
- Existing workflow.
- Solution design.
- Integration mapping.
- Configuration changes.
- Deployment steps.
- Acceptance tests.
- Evaluation results.
- Known limitations.
- Success measurement methodology.

---

# 38. Portfolio and demonstration requirements

Create a README that a recruiter can understand quickly and an engineer can inspect deeply.

The README must include:

1. Product summary.
2. Real business problem.
3. Customer scenarios.
4. Working screenshots.
5. Architecture overview.
6. Technology stack.
7. Quick-start instructions.
8. Demo credentials for local synthetic environments only.
9. Example workflows.
10. Integration capabilities.
11. AI evaluation methodology.
12. Verified results.
13. Security model.
14. Deployment instructions.
15. Known limitations.

Produce a scripted three-minute demonstration.

Suggested sequence:

- Open the RelayForge dashboard.
- Select Northstar Software.
- Inspect connected systems.
- Trigger a support ticket workflow.
- Observe AI investigation and evidence.
- Approve a proposed action.
- Observe successful completion.
- Switch to Meridian Logistics.
- Run a different operational workflow.
- Demonstrate that the shared platform requires no customer-specific code fork.
- Show an actual evaluation report.
- Demonstrate a recoverable failure.

Create a separate technical walkthrough covering:

- Architecture decisions.
- Data model.
- Temporal execution.
- Tenant isolation.
- AI security.
- Integration reliability.
- Customer configuration.
- Deployment trade-offs.

Do not generate misleading screenshots of functionality that does not exist.

---

# 39. Real customer pilot readiness

Prepare the platform for a controlled pilot with a consenting organization.

Create a pilot readiness checklist covering:

- Customer authorization.
- Defined business problem.
- Approved data sources.
- Data handling expectations.
- Integration permissions.
- Baseline measurements.
- Scope limitations.
- Human approval requirements.
- Rollback strategy.
- Acceptance criteria.
- User feedback collection.
- Security review.
- Support ownership.
- Pilot termination and data deletion.

Begin with read-only integrations or shadow-mode operation.

Move to external write actions only after explicit customer approval and successful validation.

Record actual customer feedback only when obtained.

Never claim a customer deployment occurred merely because a simulated implementation exists.

---

# 40. Implementation phases and acceptance gates

Execute development incrementally.

Do not attempt to implement the entire project in one pass.

## Phase 0 — Product requirements and architecture

Create:

- PRODUCT_REQUIREMENTS.md
- CONTRIBUTING.md
- ARCHITECTURE.md
- IMPLEMENTATION_PLAN.md
- ACCEPTANCE_CRITERIA.md
- PROGRESS.md
- Initial threat model.
- Initial ADRs.
- Customer discovery templates.
- Repository foundation.

Acceptance gate:

- Requirements are internally consistent.
- Core architecture is documented.
- Initial vertical slice is precisely defined.
- Major security and reliability risks are identified.

## Phase 1 — Runnable platform foundation

Implement:

- FastAPI application.
- React application.
- PostgreSQL models.
- Database migrations.
- Authentication.
- Organization management.
- Basic roles and permissions.
- Tenant isolation.
- Docker Compose.
- Initial CI.

Acceptance gate:

- Application starts through documented commands.
- Authentication works.
- Two organizations can be created.
- Cross-tenant access is blocked.
- Frontend communicates with the actual backend.
- Core tests pass.

## Phase 2 — First complete vertical slice

Implement:

- Support event ingestion.
- Simulated support integration.
- Minimal knowledge search.
- Deterministic mock model.
- Temporal workflow.
- Approval queue.
- Simulated external action.
- Execution history.

Acceptance gate:

- A ticket triggers an end-to-end workflow.
- The workflow generates a structured recommendation.
- A human can approve the proposed action.
- Approved action executes.
- Execution history is visible.
- Duplicate event submission is handled.
- No paid external APIs are required.

## Phase 3 — Reusable enterprise integration engine

Implement:

- Connector SDK.
- Generic REST connector.
- PostgreSQL connector.
- CSV connector.
- Slack connector.
- GitHub connector.
- Durable event handoff.
- Incremental synchronization.
- Data normalization.
- Connector contract tests.

Acceptance gate:

- Multiple data sources are functional.
- Authentication and rate-limiting errors are handled.
- Synchronization is recoverable.
- At least one real integration can be verified when credentials are provided.

## Phase 4 — Applied AI and policy enforcement

Implement:

- OpenAI provider.
- Anthropic provider.
- Structured generation.
- Enterprise RAG.
- Tool registry.
- Agent runtime.
- Policy engine.
- Prompt-injection defenses.
- Evaluation framework.

Acceptance gate:

- AI outputs are validated.
- Recommendations include evidence.
- Unauthorized tools are blocked.
- Tenant boundaries hold during retrieval.
- Repeatable evaluations execute successfully.
- Mock and live provider results are clearly separated.

## Phase 5 — Customer implementation expansion

Implement:

- Complete Northstar Software configuration.
- Complete Meridian Logistics configuration.
- Customer-specific policies.
- Customer data mappings.
- Customer implementation documentation.
- Evaluation datasets.
- End-to-end acceptance tests.

Acceptance gate:

- Both customer workflows are demonstrable.
- Shared core application code is reused.
- Customer behavior changes through configuration.
- Both customers have reproducible evaluation results.
- Operational metrics are derived from actual executions.

## Phase 6 — Reliability, security, and operational maturity

Implement:

- Advanced retries.
- External action reconciliation.
- Failure simulation.
- Observability.
- Security hardening.
- Runbooks.
- Load tests.
- Retention controls.

Acceptance gate:

- Worker restart recovery is demonstrated.
- Duplicate events are tested.
- Sensitive actions cannot bypass approvals.
- Failure states are observable.
- Security tests pass.
- Actual performance results are recorded.

## Phase 7 — Cloud deployment and customer onboarding

Implement:

- Terraform infrastructure.
- AWS deployment configuration.
- Customer-owned deployment documentation.
- Operational readiness checklist.
- Secret management.
- Deployment pipeline.
- Customer pilot materials.

Acceptance gate:

- Terraform validates.
- Container images build.
- Deployment instructions are complete.
- Infrastructure costs and limitations are documented.
- A live deployment is verified only if explicitly authorized and performed.

## Phase 8 — Portfolio completion

Implement:

- Optional Summit Construction implementation.
- Final README.
- Working application screenshots.
- Demo script.
- Customer case studies.
- Architecture walkthrough.
- Final evaluation report.
- Known limitations.
- Future roadmap.

Acceptance gate:

- A new developer can reproduce the local demo.
- Test results are documented.
- Core workflows remain functional.
- No unverified claims are presented.
- Project documentation communicates both technical engineering and customer value.

---

# 41. Feature prioritization

Classify features as P0, P1, or P2.

## P0 — Required for a credible portfolio

- Multi-tenancy.
- Authentication.
- Tenant isolation.
- Connector framework.
- At least three working data source integrations.
- Durable workflow execution.
- Structured AI outputs.
- Evidence-backed retrieval.
- Human approvals.
- Two distinct customer implementations.
- Evaluation framework.
- Execution monitor.
- Local deployment.
- End-to-end tests.
- Architecture and customer documentation.

## P1 — Production-oriented differentiators

- Verified live external integrations.
- Advanced OAuth handling.
- Reliable event handoff.
- Side-effect reconciliation.
- Policy enforcement.
- Failure simulation.
- Observability.
- Cloud infrastructure.
- Security testing.
- Customer pilot preparation.

## P2 — Expansion opportunities

- Salesforce integration.
- Google Drive integration.
- Advanced visual workflow editing.
- Additional customer implementations.
- Enterprise SSO.
- Advanced model routing.
- Custom connector developer portal.

Do not prioritize P2 work while important P0 capabilities are incomplete.

---

# 42. Definition of done for every feature

A feature may be marked complete only when:

- Actual functionality exists.
- Relevant APIs are implemented.
- Authorization is enforced.
- Validation is implemented.
- Failure handling exists.
- Appropriate tests exist.
- Tests have been executed.
- Important edge cases are covered.
- Documentation is updated.
- No secrets are exposed.
- No unrelated functionality is broken.
- The feature is integrated with the rest of the application.
- Known limitations are documented.

A UI mockup, placeholder method, unexecuted test, or undocumented simulation does not constitute a completed feature.

---

# 43. Engineering documentation

Contributor expectations live in `CONTRIBUTING.md`. Architecture, security, and phase status live in the documents listed in `README.md`.

`PROGRESS.md` records:

- Current phase.
- Completed tasks.
- Remaining tasks.
- Last verified application state.
- Files modified.
- Test commands executed.
- Actual test outcomes.
- Known failures.
- Blockers.
- Architecture decisions.
- Outstanding security concerns.
- Next recommended task.

`IMPLEMENTATION_PLAN.md` is the implementation roadmap.

Product requirements must not be silently altered. If a requirement changes, record the reason and consequences.

---

# 44. Change protocol

Before changing behavior:

1. Read `PRODUCT_REQUIREMENTS.md`.
2. Read `IMPLEMENTATION_PLAN.md`.
3. Read `ACCEPTANCE_CRITERIA.md`.
4. Read `PROGRESS.md`.
5. Inspect repository state.
6. Review relevant existing code.
7. Identify the highest-priority incomplete task.
8. Identify blockers and dependencies.
9. Continue from the existing implementation.

Do not regenerate functioning components.

Do not overwrite unrelated changes.

After changing behavior:

1. Run relevant formatting and linting.
2. Run relevant tests.
3. Verify the implementation works.
4. Review security implications.
5. Update documentation.
6. Update `PROGRESS.md`.
7. Report actual results.
8. Identify the next incomplete task.

Do not mark tasks complete based on intended behavior.

If an external service, credential, or infrastructure environment is unavailable, document the blocker and use a clearly labeled simulation where appropriate.

---

# 45. Non-negotiable engineering standards

- No fabricated performance numbers.
- No fabricated customer outcomes.
- No fake dashboard metrics.
- No hidden mock production functionality.
- No hardcoded credentials.
- No unrestricted SQL execution from AI agents.
- No unrestricted shell access.
- No unrestricted external HTTP tools.
- No disabled security controls to simplify demos.
- No unnecessary microservices.
- No undocumented architectural changes.
- No arbitrary dependency additions.
- No silent test failures.
- No empty functions presented as complete implementations.
- No fake external integration status.
- No unsupported compliance claims.
- No automatic spending on cloud infrastructure or model APIs.
- No use of sensitive real customer data without permission.

Write clear, understandable, maintainable code.

Favor practical technical trade-offs over résumé keyword accumulation.

---

# 46. Final success criteria

A complete RelayForge release should demonstrate that the platform can:

- Translate customer problems into technical requirements.
- Integrate heterogeneous enterprise systems.
- Build reusable data pipelines.
- Develop reliable customer-specific workflows.
- Implement applied AI with measurable quality.
- Protect enterprise data and permissions.
- Control sensitive external actions.
- Handle distributed system failures.
- Deploy cloud-native applications.
- Diagnose operational problems.
- Communicate architecture and trade-offs.
- Evaluate technical and business outcomes.
- Support customer onboarding and ongoing operations.

The product should demonstrate an enterprise implementation that can be cloned, executed, inspected, and discussed with evidence.

---

# 47. Implementation sequence

Initialize the project foundation before feature work:

1. Create `PRODUCT_REQUIREMENTS.md`.
2. Create `ARCHITECTURE.md`.
3. Create `IMPLEMENTATION_PLAN.md` with phase-level tasks.
4. Create `ACCEPTANCE_CRITERIA.md`.
5. Create `PROGRESS.md`.
6. Create the initial threat model.
7. Create initial architecture decision records.
8. Define the Northstar Software vertical slice.
9. Identify essential dependencies and local setup requirements.

Review the plan for unnecessary complexity and resolve inconsistencies.

Implement phases in order. Do not start the next phase until the current acceptance criteria have been verified.

Each phase boundary must record:

- What was implemented.
- What was tested.
- Actual test results.
- Known limitations.
- Remaining risks.
- Commands to reproduce the implementation.
- The recommended next development step.
