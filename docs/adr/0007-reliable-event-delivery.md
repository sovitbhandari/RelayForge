# ADR 0007: Reliable event delivery

## Context

Webhook handlers can acknowledge an event and then fail to start a workflow. Distributed execution is at-least-once. Exactly-once claims would be false.

## Decision

Persist inbound events durably with unique deduplication constraints. Use a transactional outbox or equivalent recoverable handoff from PostgreSQL to Temporal. Acknowledge inbound events only after durable persistence. Support retry, replay, and dead-letter handling.

Phase 2 implements this with `events`, `outbox_messages`, and `app.claim_outbox`. The worker dispatcher starts Temporal workflows with deterministic IDs derived from organization and event identity.

## Alternatives considered

- Start Temporal directly inside the webhook request with no outbox
- Kafka as the first event bus
- In-memory queues

## Benefits

- Recoverable handoff without extra messaging infrastructure
- Duplicate delivery becomes a handled case
- Delivery guarantees can be documented honestly

## Trade-offs

- Dispatcher lag must be monitored
- Consumers and activities must be idempotent

## Consequences

Do not claim exactly-once distributed execution. Failed business events are not silently discarded.
