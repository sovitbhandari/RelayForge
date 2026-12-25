# ADR 0012: Connector SDK inside the modular monolith

## Context

Phase 2 called the simulated Northstar API through a dedicated HTTP client. Phase 3 requires reusable connector contracts, a registry, and multiple organization-scoped instances without forking core application code.

## Decision

Keep the connector SDK in `apps/api/src/relayforge/connectors`. The API and Temporal worker already share that package. Connectors advertise capabilities and implement only the operations they support. Shared runtime code owns authorization, retries, auditing, SSRF checks, and credential resolution.

Do not create an empty `packages/connectors` distribution until a second independently versioned consumer exists.

## Alternatives considered

- Leave Northstar as a privileged special case
- One universal connector method set that forces unsupported operations to raise
- A separately deployed connector microservice

## Consequences

Northstar becomes a simulated connector implementation. Workflow activity names stay stable so existing Temporal histories remain replayable. Customer field names stay in mappings, not connector internals.
