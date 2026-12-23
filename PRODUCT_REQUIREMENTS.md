# RelayForge product requirements

This document restates the product requirements from `PROJECT_SPEC.md` in implementation form. The specification remains authoritative.

## Product summary

RelayForge is an open-source enterprise platform for connecting fragmented systems, orchestrating durable workflows, applying evidence-backed AI investigation, enforcing human approval, and measuring operational outcomes across multiple customers without forking core application code.

It is a Forward Deployed Engineering platform, not a chatbot, LLM wrapper, or CRUD dashboard.

## North-star capabilities

| ID | Capability | Meaning |
| --- | --- | --- |
| A | Enterprise connectivity | Authenticate, retrieve, synchronize, and exchange data with heterogeneous systems |
| B | Intelligent decision support | Analyze ambiguous information, retrieve evidence, classify issues, recommend actions, select approved tools |
| C | Reliable execution | Durable workflows, deterministic rules, retries, idempotency, recovery, human approval |
| D | Customer-specific deployment | Separate environments, rules, permissions, integrations, and workflows through configuration |
| E | Measurable outcomes | Reproducible datasets, baselines, acceptance tests, and implementation reports |

Every major feature must contribute to at least one of these capabilities.

## Users

- Forward Deployed Engineer
- Customer Administrator
- Operations Analyst
- Human Approver
- Engineering and Security Team

## Initial vertical slice

Before a broad platform, RelayForge must complete a SaaS support investigation workflow:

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
11. Execution history displays every step.
12. Evaluation and operational metrics are recorded.

The slice starts with deterministic simulated systems and a mock AI provider. The local demo must run without paid cloud services or external API subscriptions.

Detailed slice definition: `docs/architecture/northstar-vertical-slice.md`.

## Multi-tenant identity

Required entities, introduced as their phases land:

- Organization, User, Membership, Role, Permission, Session, APIKey
- Integration, CredentialReference, DataSource
- Document, DocumentVersion, DocumentChunk
- Event
- WorkflowDefinition, WorkflowVersion, WorkflowExecution, StepExecution
- AgentExecution, ToolInvocation, ApprovalRequest
- AuditRecord, Policy
- EvaluationDataset, EvaluationRun
- UsageRecord, DeploymentConfiguration

Identity requirements:

- Organization-scoped authorization
- Short-lived access tokens
- Refresh-token rotation and revocation
- Organization switching
- Role-based access control
- Service-account support
- Scoped, expiring, rotatable API keys
- Tenant-scoped background execution, object storage, vector retrieval, and caching
- PostgreSQL row-level security on sensitive tenant-owned tables
- Transaction-local tenant context that cannot leak across pooled connections

Organizational roles:

- Owner
- Administrator
- Workflow Developer
- Operator
- Approver
- Viewer

Permission matrix: `docs/security/permission-matrix.md`.

## Integrations

Priority 1: Generic REST, PostgreSQL, CSV, Slack, GitHub.

Priority 2: Zendesk, Google Drive, Salesforce.

Connectors are incomplete if only a configuration screen exists. Inbound webhooks require signature validation when supported, timestamp validation, replay protection, deduplication, durable persistence, asynchronous processing, and failed-event recovery. Outbound actions require stable idempotency keys, execution records, response validation, and reconciliation for uncertain outcomes.

Configurable REST integrations require SSRF protections.

## Workflows, AI, and approvals

- Temporal is the durable orchestration engine.
- Workflows are versioned declarative definitions, not arbitrary code.
- AI outputs are schema-validated.
- Recommendations include evidence.
- Sensitive actions require approval.
- Approved parameters are immutable or version-bound.
- Policy enforcement is server-side and applies during background execution.

## Customers

| Customer | Domain | Status in product story |
| --- | --- | --- |
| Northstar Software | SaaS technical support | First vertical slice; fictional |
| Meridian Logistics | Shipment delay operations | Second implementation on the same core; fictional |
| Summit Construction | Daily site-report consolidation | Expansion after the first two are reliable; fictional |

Synthetic discovery must be labeled hypothetical. Do not invent interviews or real customer feedback.

## Frontend

A professional enterprise application with real backend data, authorization, loading states, pagination, validation, and error handling. Simulated demo data must be labeled. Pages must not show fabricated production statistics.

Required surfaces, delivered incrementally:

- Operations overview
- Integrations
- Data sources and knowledge
- Workflows
- Execution detail
- Approval inbox
- Agent playground
- Evaluations
- Customer environments
- Administration

## Local and cloud operation

- Docker Compose local environment with health checks
- Documented Make commands that actually run
- Local demo without paid model credentials
- Terraform for AWS, validated without automatically applying paid resources
- Managed multi-tenant and customer-owned deployment models, documented only to the extent implemented and tested

## Non-negotiable constraints

- No fabricated metrics, outcomes, or integration status
- No hidden mocks presented as production
- No disabled security controls for demos
- No silent test failures
- No automatic cloud or model spend
- No compliance certification claims

## Phase mapping

Implementation proceeds through the phases in `IMPLEMENTATION_PLAN.md`. Phase N+1 does not start until Phase N acceptance criteria are verified.
