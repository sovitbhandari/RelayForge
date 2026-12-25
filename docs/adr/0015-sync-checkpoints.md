# ADR 0015: Synchronization checkpoints and Temporal jobs

## Context

Connector synchronization can fail mid-page. Advancing a checkpoint past unprocessed records would silently drop data.

## Decision

Persist organization-scoped sync jobs and checkpoints in PostgreSQL. Execute synchronization through a Temporal workflow on the existing worker. Advance a checkpoint only after the corresponding page is validated, normalized, and stored. Failed jobs keep the previous checkpoint. Temporal owns durable retries; the database owns job state, counts, and history.

## Alternatives considered

- Update the checkpoint before processing a page
- Run synchronization inline in the API request
- Introduce a second scheduler besides Temporal

## Consequences

Interrupted jobs resume from the last durable checkpoint. Exactly-once import is not claimed; record upserts use source identifiers for deduplication.
