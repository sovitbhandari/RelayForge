# ADR 0002: Temporal versus a custom queue

## Context

RelayForge workflows include retries, human approval waits, cancellation, and recovery after worker termination. The specification requires Temporal as the durable orchestration engine.

## Decision

Use Temporal and the Temporal Python SDK for workflow execution starting in Phase 2. Do not build a custom durable workflow runtime. Phase 1 does not start Temporal because identity and tenant isolation must be verified first.

Phase 2 implements `SupportInvestigationWorkflow`, activity retries, approval signals, and a local Compose Temporal development server. Local auto-setup Temporal is not a production deployment.

## Alternatives considered

- Celery or RQ with ad hoc state machines
- PostgreSQL-backed job tables only
- Cloud vendor workflow engines

## Benefits

- Durable timers, signals, queries, and retries
- Replay-based recovery
- Explicit workflow history

## Trade-offs

- Additional local infrastructure
- Workflow code must remain deterministic
- Production Temporal requires a deliberate managed or self-hosted strategy

## Consequences

Local development Temporal is not treated as production-ready. Workflow definitions remain declarative and versioned. Nondeterministic I/O lives in activities.
