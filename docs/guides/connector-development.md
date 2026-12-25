# Connector development guide

## Add a connector

1. Implement `BaseConnector` in `apps/api/src/relayforge/connectors/`.
2. Advertise only the capabilities the connector actually supports.
3. Validate configuration before persisting an integration.
4. Use shared HTTP, SSRF, credential, mapping, and error helpers.
5. Register the connector in `registry.py`.
6. Add contract tests that use deterministic fixtures.
7. Document limitations, idempotency, and whether the connector is simulated.

## Rules

- Do not accept arbitrary SQL, shell, or unrestricted URLs from workflows or agents.
- Do not return secrets from connector methods into API responses.
- Treat provider payloads as untrusted.
- Classify errors into the shared categories.
- Do not retry sensitive writes when the outcome is uncertain.
- Keep provider-specific pagination and authentication inside the connector.

## Local fixtures

The simulations service exposes labeled GitHub, Slack, and REST fixtures on port 8090. Regular tests must use those fixtures. Live provider checks are opt-in.
