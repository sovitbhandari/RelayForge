# Worker recovery runbook

Temporal is the durable orchestration engine. Worker process termination must not lose an accepted support event or an in-flight approval wait.

## Symptoms

- Executions remain `queued`, `processing`, or `waiting_approval`
- Outbox rows stay `pending` or `dead_letter`
- Temporal UI shows workflow tasks with no active poller

## Checks

```
docker compose ps worker temporal
docker compose logs --tail=200 worker
curl http://localhost:8000/ready
```

Confirm the worker uses `DATABASE_URL` with the `relayforge_app` role and the same `TEMPORAL_TASK_QUEUE` as the dispatcher.

## Recovery

```
docker compose start worker
```

If the worker image is stale:

```
docker compose up --build -d worker
```

Accepted events remain in PostgreSQL. The dispatcher reclaims pending outbox rows. Temporal retries activities according to the workflow retry policy. Approval signals sent while the worker is down are retained by Temporal and processed after restart.

## Duplicate safety

Workflow IDs are `support-{organization_id}-{event_id}`. Restarting a worker must not create a second logical external action. The action record and simulated `Idempotency-Key` prevent duplicate writes.

## Do not

- Delete Temporal history to "unstick" a demo unless the local volume is being intentionally reset
- Use the migrator or superuser role in the worker
- Claim exactly-once execution after recovery
