#!/bin/bash
set -euo pipefail

echo "Running database migrations..."
alembic upgrade head

if [ "${SEED_DEMO_DATA:-false}" = "true" ]; then
  echo "Seeding synthetic demo data..."
  python -m relayforge.seed
fi

exec uvicorn relayforge.main:app --host 0.0.0.0 --port 8000
