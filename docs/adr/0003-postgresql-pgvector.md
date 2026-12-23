# ADR 0003: PostgreSQL and pgvector versus additional databases

## Context

RelayForge needs relational tenancy, durable events, audit records, full-text search, and later vector retrieval. Additional databases would increase operational cost.

## Decision

Use PostgreSQL as the system of record. Enable pgvector for embeddings. Use PostgreSQL full-text search together with vector similarity for hybrid retrieval. Use Redis for ephemeral coordination such as rate limiting, not as a second source of truth.

## Alternatives considered

- Dedicated vector database
- Elasticsearch as a required search cluster
- Document database for tenant data

## Benefits

- One transactional store for tenancy, events, and retrieval metadata
- RLS and relational constraints in the same system
- Simpler local Compose environment

## Trade-offs

- Vector scale is bounded by PostgreSQL operational characteristics
- Hybrid ranking must be implemented carefully

## Consequences

Phase 1 already runs the pgvector image so later retrieval work does not require a database swap. No second database is introduced without a demonstrated requirement.
