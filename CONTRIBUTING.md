# Contributing

RelayForge is specified in `PROJECT_SPEC.md` and `PRODUCT_REQUIREMENTS.md`. Read those documents, `ARCHITECTURE.md`, and `SECURITY.md` before changing behavior.

## Development

```
cp .env.example .env
make setup
make seed
make dev
make test
make lint
```

## Expectations

- Keep changes inside the current phase unless the current acceptance gate has been verified.
- Add tests for authorization, tenancy, validation, and failure behavior.
- Use parameterized database operations. Never interpolate SQL from user or model input.
- Validate authorization on the server, including background execution.
- Keep customer-specific names and mappings in configuration, not in shared core modules.
- Update documentation when behavior changes.
- Do not commit secrets.
- Do not fabricate metrics, evaluation accuracy, or customer outcomes.
- Do not disable tests to obtain a passing build.
- Do not disable security controls to simplify demos.
- Label simulated integrations and synthetic data clearly.

## Pull requests

Describe the customer or engineering outcome, the verification commands that were actually run, and known limitations.
