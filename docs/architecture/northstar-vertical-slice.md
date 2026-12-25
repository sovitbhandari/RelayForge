# Northstar Software vertical slice

This is the first complete RelayForge workflow. Northstar Software is a fictional SaaS company. Discovery details are hypothetical engineering scenarios, not records of real interviews.

## Why this slice exists

The slice proves the platform can receive a tenant-scoped operational event, investigate it with evidence, obtain human approval, perform an authorized action, and show what happened. Broader connectors, additional customers, and a visual editor wait until this path works.

## Actors

- Northstar support event source, initially a simulated support API
- RelayForge control plane
- Temporal workflow worker
- Knowledge store containing Northstar technical documentation
- Mock AI provider
- Human approver with the Approver or Administrator role
- Simulated ticket action endpoint

## Preconditions

- A Northstar organization exists.
- An authenticated user or inbound integration can submit a support ticket event.
- Simulated support, customer-record, and knowledge data are seeded.
- The mock model provider is configured. Paid model credentials are not required.

## Trigger

`support.ticket.created`

The event contains a source event identifier, ticket identifier, and organization binding derived from the authenticated integration, not from an untrusted payload field alone.

## Sequence

1. Ingest the event.
2. Validate schema and organization.
3. Deduplicate on organization, source, and source event identifier.
4. Persist the event and a recoverable scheduling record.
5. Start Temporal workflow `support-investigation`.
6. Retrieve ticket and customer context through the Northstar connector implementation of the shared connector contracts.
7. Classify the issue and apply deterministic urgency rules.
8. Retrieve relevant knowledge documents.
9. Search related GitHub issues or incident records when those connectors exist; the first slice may use simulated incident fixtures.
10. Generate a structured investigation summary and recommended resolution with evidence.
11. Draft a customer response.
12. If the recommended action is customer-facing or otherwise sensitive, create an approval request and wait.
13. An authorized user approves or rejects.
14. On approval, revalidate policy and execute the simulated ticket response action with a stable action identifier.
15. Record workflow outcome, step history, evaluation data, and operational metrics.

## Structured recommendation

The mock or live model must return a schema-validated object containing at least:

- classification
- urgency
- summary
- recommended action
- evidence references
- confidence or uncertainty indicator
- escalation required flag

Invalid model output fails the step in a recoverable, inspectable way. It does not execute an external action.

## Approval requirements

Customer-facing responses require approval. The approval request includes the exact action parameters, evidence, risk classification, and expiration. Parameter changes invalidate the approval. Repeated approval submissions must not duplicate the external side effect.

## Success criteria

- End-to-end execution from ticket event to recorded outcome
- Structured recommendation with evidence
- Human approval or rejection path
- Visible execution history
- Duplicate event does not start a second effective workflow
- Local run with simulated systems and mock model
- Tenant B cannot observe Tenant A's ticket, recommendation, or approval

## Explicit non-goals for the first slice

- Drag-and-drop workflow editing
- Live Zendesk verification
- Multi-customer logistics execution
- Production Temporal deployment
- Claimed customer time savings

## Relationship to phases

- Phase 1 provides identity, organizations, and tenant isolation used by the slice.
- Phase 2 implements the slice with simulated systems and a mock model. The verified local path is documented in `docs/runbooks/local-demo.md`.
- Phase 3 replaces simulated connectors with the reusable connector SDK.
- Phase 4 adds live model providers, RAG quality, policy enforcement, and evaluations.
- Phase 5 completes the Northstar dataset and acceptance tests.
