# Connector SDK architecture

Phase 3 introduces reusable connector contracts inside the modular monolith. See ADR 0012.

## Boundaries

- Connector implementations own provider-specific HTTP, SQL, file, and payload details.
- Shared runtime code owns tenant loading, credential resolution, SSRF checks, retries for reads, auditing, metrics, and error classification.
- Workflows and agents never receive another organization's integration records.
- Customer field names live in mappings, not connector internals.

## Contracts

Each connector advertises a definition:

- unique type, display name, description, version
- capabilities
- configuration schema
- authentication requirements
- supported operations
- action risk classification

Unsupported operations raise `unsupported_operation`. Callers must inspect advertised capabilities instead of assuming every connector implements every method.

## Runtime flow

1. Load the integration with organization scope. Missing or foreign rows return 404.
2. Validate configuration.
3. Resolve credentials by reference.
4. Invoke the connector operation.
5. Record latency, outcome, and record counts.
6. Map classified errors to API errors without leaking secrets.

## Northstar

The simulated Northstar support API is a connector implementation (`northstar_support`). Workflow activity names are unchanged so existing Temporal histories remain replayable. If an organization has no Northstar integration row, the Phase 2 client remains as a compatibility fallback for tests that do not seed Phase 3 data.
