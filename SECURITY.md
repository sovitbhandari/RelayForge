# Security

RelayForge is a multi-tenant enterprise platform. Security controls are required product behavior.

This document describes intended controls. It is not a certification claim.

## Reporting

If you find a vulnerability, do not open a public issue with exploit details. Contact the repository maintainers privately.

## Current controls

- Argon2 password hashing
- Short-lived JWT access tokens
- Refresh-token hashing, rotation, and family revocation
- Server-side RBAC
- Organization membership checks
- PostgreSQL RLS with a least-privilege application role
- Transaction-local tenant context
- CORS restricted to configured origins
- Generic authentication errors
- Audit records for authentication and administration events
- Synthetic local credentials that production mode rejects
- SPA access tokens kept in memory; refresh tokens stored in HttpOnly cookies
- CSRF double-submit protection for cookie refresh and logout
- API key authentication with required scopes intersected with role permissions
- Support event ingestion, approvals, and knowledge retrieval scoped to the authenticated organization
- Simulated Northstar writes require approval revalidation and an idempotency key

## Data handling

- Do not commit secrets
- Do not log passwords, raw tokens, or API key secrets
- Tenant-owned administration data is organization-scoped
- Demo data is synthetic and labeled

## Local credentials

Local demo users and passwords are documented in `README.md` for synthetic environments only. They are not production credentials.

## Later controls

Live connectors, webhook signature verification, hybrid retrieval, and agent tool execution introduce additional threats documented in `docs/security/threat-model.md`. Those controls remain incomplete until their phases land and tests pass.

## Guarantees not claimed

- SOC 2, HIPAA, GDPR, or other certification
- Tamper-proof audit logs against privileged infrastructure administrators
- Exactly-once distributed execution
- Permission-aware enterprise retrieval beyond the access model actually implemented
