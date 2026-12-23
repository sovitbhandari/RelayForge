# ADR 0005: AI provider abstraction

## Context

RelayForge must support OpenAI, Anthropic, and a deterministic mock provider. Providers differ in tool calling and structured output. The local demo cannot require paid credentials.

## Decision

Define a provider interface for structured generation, tool calling, embeddings where applicable, usage metadata, timeouts, and normalized errors. Organizations or environments configure approved models. The mock provider is the default local implementation.

## Alternatives considered

- Direct OpenAI SDK calls throughout the codebase
- A heavyweight agent framework as the only model interface
- Live models required for local development

## Benefits

- Local deterministic tests
- Provider contract tests
- Clear separation of mock and live results

## Trade-offs

- Lowest-common-denominator API must still expose provider-specific capabilities honestly
- Abstraction cannot hide incompatible tool semantics

## Consequences

Unprivileged users cannot switch models freely. Credentials are stored as secrets. Full sensitive prompts are not logged by default.

Phase 2 ships the typed provider interface and deterministic mock provider only. Live OpenAI and Anthropic providers remain Phase 4 work. Mock output is labeled `provider: mock` and `model: deterministic-support-mock-v1`.
