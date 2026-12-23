# Event ingestion runbook

## Accept path

`POST /api/v1/events` requires authentication, `X-Organization-Id`, and `workflows.execute`.

The API:

1. Validates the support ticket event schema
2. Deduplicates on organization, source, and source event ID
3. Persists the event and an outbox message in one transaction
4. Returns `202` only after that durable write

## Duplicate events

A repeated source event ID returns the original event with `duplicate: true`. It does not enqueue a second workflow.

## Failure handling

- Invalid payloads return `422`
- Missing published workflow returns `409`
- Cross-tenant access returns `404` after authentication
- Dispatcher failures leave the outbox row pending or dead-lettered; the event is not silently dropped

## Inspection

```
GET /api/v1/events
GET /api/v1/executions
```

Processing status values include `queued`, `scheduled`, `processing`, `waiting_approval`, `completed`, and terminal failure or rejection states.
