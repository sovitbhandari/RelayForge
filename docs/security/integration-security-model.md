# Integration security model

This document does not claim compliance certification.

## Tenant isolation

- Integration, credential, mapping, sync, and normalized-record rows include `organization_id`.
- APIs load those rows only after membership checks.
- Cross-tenant access returns 404.
- Background sync activities set transaction-local tenant context before reading jobs or writing records.
- A sync activity invoked with the wrong organization cannot process another tenant's job.

## Credentials

- Integration rows store credential references, not plaintext secrets.
- Local payloads are Fernet-encrypted.
- API responses, audit metadata, logs, and error details redact nested secret fields.
- Production mode refuses the labeled development encryption key.
- The store interface is ready for AWS Secrets Manager in Phase 7.

## Destination policy

HTTP connectors allow only `http` and `https`, reject embedded credentials, resolve hostnames, pin the request to a resolved address, re-validate redirects, and strip credentials on cross-host redirects. Cloud metadata addresses are always blocked. Private destinations are blocked unless a development allowlist names a specific simulation host and port. Production ignores the development allowlist.

## Database and CSV

External PostgreSQL access is allowlisted and read-only. CSV uploads are size-limited and stored under organization prefixes.

## External writes

Sensitive writes reuse the approval mechanism. Uncertain outcomes are not blindly retried. Northstar writes keep the Phase 2 idempotency key and reconciliation path. Slack `chat.postMessage` has no provider idempotency key; uncertain Slack writes must be reconciled by operators before a second send.
