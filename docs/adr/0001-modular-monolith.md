# ADR 0001: Modular monolith versus microservices

## Context

RelayForge needs a control plane, later workflow workers, connectors, and a web application. The specification forbids introducing microservices merely to increase architectural complexity.

## Decision

Implement a modular monolith for the control plane in `apps/api`, a separate web application in `apps/web`, and independent Temporal workers when workflow execution begins. Keep module boundaries inside the monolith: identity, audit, integrations, events, workflows, approvals, and evaluations.

## Alternatives considered

- Many independently deployed domain microservices
- A single process that also runs workflows inline
- Serverless functions per API group

## Benefits

- Simpler local development and transactions
- Easier tenant-isolation enforcement
- Clear later extraction points if a module develops an independent scaling need

## Trade-offs

- The API process can become large
- Module discipline must be maintained without network boundaries

## Consequences

Phase 1 ships one API service. Workers are added for durable execution, not as a general decomposition strategy. Kafka, service meshes, and Kubernetes are out of scope unless a later demonstrated requirement appears.
