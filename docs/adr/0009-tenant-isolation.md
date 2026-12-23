# ADR 0009: Tenant isolation

## Context

RelayForge is multi-tenant from the first runnable release. Application filters alone are insufficient defense in depth. Connection pooling can leak session state if tenant context is set incorrectly.

## Decision

Isolate tenants with authenticated organization context, application authorization, organization-scoped queries, and PostgreSQL RLS on sensitive tenant-owned tables. Use a non-bypass application role. Set user and organization context with transaction-local `set_config`. Test isolation with application credentials.

## Alternatives considered

- Separate databases per tenant from day one
- Application filters without RLS
- Session-level `SET` for tenant GUCs

## Benefits

- Accidental missing filters are less likely to leak rows
- Local development still uses one database
- Pool reuse cannot retain the previous request's tenant

## Trade-offs

- RLS policy design is more involved for membership listing
- Migrations and bootstrap need a separate role
- RLS does not replace application checks

## Consequences

Customer-owned dedicated deployments remain a later deployment model. Managed multi-tenancy still requires the controls in this ADR. Superuser test connections are not accepted as proof of isolation.
