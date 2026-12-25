# ADR 0013: Encrypted credential references

## Context

Integration records must not store plaintext secrets. Secrets must not appear in API responses, logs, audit records, Temporal histories, or error messages.

## Decision

Store credentials in `credential_references`. Integration rows keep only the credential identifier. Local and development deployments encrypt payloads with Fernet using `CREDENTIAL_ENCRYPTION_KEY`. Environment-backed credentials store an environment variable name, not the secret value.

The abstraction is a `CredentialStore` interface so Phase 7 can add AWS Secrets Manager without changing integration APIs.

## Alternatives considered

- Plaintext JSON on the integration row
- Returning secrets to the frontend after save
- Requiring AWS Secrets Manager for local development

## Consequences

Credential create and update accept secrets once. Subsequent reads return metadata only. Production mode refuses the labeled development encryption key.
