# Northstar Software implementation guide

> Northstar Software is fictional. This guide describes the local synthetic implementation, not a live customer deployment.

## Scope

Phase 2 implements one support investigation workflow:

1. Ingest a `support.ticket.created` event
2. Retrieve simulated ticket and customer records
3. Search tenant-scoped knowledge documents and simulated incidents
4. Generate a deterministic mock investigation
5. Request human approval
6. Write one simulated customer response after approval

The simulated Northstar support API is consumed through the reusable connector framework. GitHub and Slack can be configured as separate organization integrations. Live Zendesk and paid model providers remain out of scope.

## Configuration

- Organization slug: `northstar-software`
- Workflow key: `support-investigation`
- Published version: `1`
- Simulated API: `NORTHSTAR_SIM_URL`
- Knowledge collection: `northstar-docs`

Customer-specific names stay in seed data and simulated fixtures. Core workflow, approval, and tenancy code is shared.

## Synthetic fixtures

Tickets: `NS-1001` through `NS-1004`. `NS-INVALID-AI` exists only so tests can verify invalid mock output handling and is hidden from the operator ticket list.

Documents cover SSO login, API rate limits, production incidents, and API authentication errors.

## Actors

| Role | Demo user | Phase 2 actions |
| --- | --- | --- |
| Owner | olivia.t@example.org | Submit events, inspect executions, approve |
| Approver | yuki.t@example.com | Review and decide approvals |
| Viewer | george.a@example.org | Read tickets, executions, and approvals; cannot submit or decide |
| Administrator | victor.l@example.com | Same operational rights as Owner except Owner assignment |

## Success criteria

- End-to-end execution from ticket event to recorded outcome
- Structured recommendation with evidence
- Approval or rejection path
- Visible execution history
- Duplicate event does not start a second workflow
- Local run without paid APIs

## Known limitations

- Keyword retrieval can return weakly related documents
- The mock provider is not a live LLM
- The simulated API is in-memory and resets independently of PostgreSQL
- Evaluation metrics are not recorded yet
- Ticket, customer, and incident field names are defined in `customers/saas-support/mappings/`
