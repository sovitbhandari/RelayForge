# Local Northstar demo runbook

This runbook reproduces the Phase 2 vertical slice. All customer systems and demo users are synthetic. The support API is simulated and is not Zendesk.

## Start the stack

```
cp .env.example .env
make setup
make seed
make dev
```

Wait until `GET http://localhost:8000/ready` succeeds and `GET http://localhost:8090/health` reports `"simulated": true`.

## Happy path

1. Sign in at http://localhost:5173 as `olivia.t@example.org` with password `RelayForge-Demo-Only-1`.
2. Select Northstar Software.
3. Open Tickets and submit `NS-1001` with a unique source event ID.
4. Open Executions and inspect retrieved ticket, customer, documents, incidents, and the mock recommendation.
5. Sign in as `yuki.t@example.com` or use an Owner/Administrator account.
6. Open Approvals, review evidence and exact action parameters, then approve.
7. Confirm the execution status becomes `succeeded` and the simulated API recorded one logical action.
8. Resubmit the same source event ID and confirm the UI reports a duplicate.

`make demo` runs the API happy path and exits non-zero if more than one simulated action is recorded or the duplicate is not detected.

## Rejection path

Submit `NS-1002`, reject the approval, and confirm the execution status is `rejected` and `GET http://localhost:8090/sim/v1/actions` contains no write for that ticket.

## Worker recovery path

1. Submit a new ticket event and wait until the execution is `waiting_approval`.
2. `docker compose stop worker`
3. Approve the request while the worker is stopped.
4. `docker compose start worker`
5. Confirm the workflow completes and writes exactly one simulated action.

## Reset simulated state

```
curl -X POST http://localhost:8090/sim/v1/admin/reset
```

Failure modes can be injected with `POST /sim/v1/admin/scenario` using `timeout`, `missing`, `temporary`, or `lost_response`. These modes exist only on the simulated API.

## Temporal inspection

Open http://localhost:8080 to inspect workflow histories. Local Temporal is a development server, not a production deployment.
