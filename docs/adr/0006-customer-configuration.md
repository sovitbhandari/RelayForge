# ADR 0006: Customer-specific configuration

## Context

Northstar, Meridian, and Summit have different domains. Separate applications or core forks would destroy the platform claim.

## Decision

Keep reusable runtime code in the platform. Store customer profiles, mappings, policies, workflow definitions, datasets, and runbooks under `customers/`. Map source fields such as `shipment_id` or `tracking_number` through configuration.

## Alternatives considered

- One codebase copy per customer
- A single universal business schema for all domains
- Runtime plugins with arbitrary customer code execution

## Benefits

- Shared fixes apply to every customer
- Customer differences remain reviewable
- Domain models can stay specific without rewriting connectors

## Trade-offs

- Configuration schemas must be expressive enough
- Some customer logic may still need carefully reviewed extension points

## Consequences

Do not put customer field names into shared connector internals. Do not execute arbitrary customer code from configuration.
