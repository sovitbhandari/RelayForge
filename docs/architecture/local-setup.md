# Local setup requirements

## Required tools

| Tool | Purpose | Phase 1 minimum |
| --- | --- | --- |
| Docker Engine and Compose | PostgreSQL, Redis, Temporal, simulations, API, worker, web | Required |
| Python 3.12 | API, migrations, tests | Required for local non-container development |
| Node.js 22+ | Web application | Required for local non-container development |
| Make | Documented project commands | Required |

## Essential runtime dependencies

- PostgreSQL 16 with pgvector, published on host port 5433 by default to avoid colliding with a local PostgreSQL install on 5432
- Redis 7
- FastAPI application
- React web application

Phase 2 also requires Temporal, Temporal UI, the simulated Northstar API, and the workflow worker. Phase 3 adds connector fixtures on the simulations service, a synthetic `customer_ops` PostgreSQL database, encrypted credential storage, and Playwright. Prometheus and Grafana remain later-phase services.

## Essential Python libraries

- FastAPI, Uvicorn
- Pydantic Settings
- SQLAlchemy 2, Alembic, psycopg
- Argon2 password hashing
- PyJWT
- Redis client
- Pytest, HTTPX, Ruff, mypy

## Essential frontend libraries

- React, TypeScript, Vite
- React Router
- TanStack Query
- React Hook Form, Zod
- Tailwind CSS
- Accessible UI primitives consistent with shadcn/ui patterns

## Environment

Copy `.env.example` to `.env` for local development. Example values are synthetic and must not be used in production.

The application refuses to start in production mode when development secrets are still in use.

## Commands

```
make setup
make dev
make seed
make test
make lint
make logs
make down
```

`make demo` runs the Phase 2 Northstar slice against the local stack. `make evaluate` fails clearly until Phase 4.
