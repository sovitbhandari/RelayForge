# ADR 0004: Declarative workflows versus unrestricted agents

## Context

The product must execute reliable business processes. Unconstrained autonomous agents are difficult to authorize, audit, and recover.

## Decision

Represent customer workflows as versioned declarative definitions executed by Temporal. Use bounded agents only as explicit workflow steps with budgets, allowlisted tools, and schema-validated outputs.

## Alternatives considered

- A single general agent that plans and acts freely
- Hardcoded Python per customer
- A visual editor as the first implementation surface

## Benefits

- Reviewable customer configuration
- Deterministic control flow around probabilistic steps
- Safer approval and policy insertion points

## Trade-offs

- Less open-ended autonomy
- Schema design must cover branching, approval, and failure handling

## Consequences

Workflow configuration cannot execute arbitrary code. A visual editor may be added only after the declarative engine works. LangGraph is optional and used only if a typed activity loop is insufficient.
