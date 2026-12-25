SHELL := /bin/bash
ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST))))
API_DIR := $(ROOT)/apps/api
WEB_DIR := $(ROOT)/apps/web
VENV := $(API_DIR)/.venv
PYTHON := $(VENV)/bin/python
PIP := $(VENV)/bin/pip
PYTEST := $(VENV)/bin/pytest
RUFF := $(VENV)/bin/ruff
MYPY := $(VENV)/bin/mypy
ALEMBIC := $(VENV)/bin/alembic

ifneq (,$(wildcard $(ROOT)/.env))
include $(ROOT)/.env
export
endif

.PHONY: setup dev seed test lint evaluate demo logs down migrate bootstrap-db api-venv web-install e2e verify-live

setup: api-venv web-install
	@if [ ! -f $(ROOT)/.env ]; then cp $(ROOT)/.env.example $(ROOT)/.env; fi
	docker compose up -d postgres redis temporal-db temporal simulations
	@echo "Waiting for PostgreSQL..."
	@until docker compose exec -T postgres pg_isready -U $${POSTGRES_SUPERUSER:-relayforge_admin} -d $${POSTGRES_DB:-relayforge} >/dev/null 2>&1; do sleep 1; done
	$(MAKE) bootstrap-db
	$(MAKE) migrate
	@echo "Setup complete. Run 'make dev' to start the stack."

api-venv:
	python3.12 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -e "$(API_DIR)[dev]"

web-install:
	cd $(WEB_DIR) && npm install

bootstrap-db:
	$(PYTHON) $(ROOT)/scripts/bootstrap_db.py

migrate:
	cd $(API_DIR) && $(ALEMBIC) upgrade head

seed:
	cd $(API_DIR) && SEED_DEMO_DATA=true $(PYTHON) -m relayforge.seed

dev:
	docker compose up --build -d
	@echo "API: http://localhost:8000"
	@echo "Web: http://localhost:5173"
	@echo "OpenAPI: http://localhost:8000/docs"

test:
	docker compose up -d postgres redis temporal-db temporal simulations
	@until docker compose exec -T postgres pg_isready -U $${POSTGRES_SUPERUSER:-relayforge_admin} -d $${POSTGRES_DB:-relayforge} >/dev/null 2>&1; do sleep 1; done
	@until docker compose exec -T temporal temporal operator cluster health --address temporal:7233 >/dev/null 2>&1; do sleep 2; done
	@until curl -fsS http://localhost:8090/health >/dev/null 2>&1; do sleep 1; done
	$(MAKE) bootstrap-db
	$(MAKE) migrate
	cd $(API_DIR) && $(PYTEST) -q
	cd $(WEB_DIR) && npm test -- --run

e2e:
	cd $(WEB_DIR) && npx playwright test

verify-live:
	$(PYTHON) $(ROOT)/scripts/verify_live_integrations.py

lint:
	cd $(API_DIR) && $(RUFF) check src tests
	cd $(API_DIR) && $(MYPY)
	cd $(WEB_DIR) && npm run lint
	cd $(WEB_DIR) && npm run typecheck

evaluate:
	@echo "Evaluation is not available until Phase 4."
	@exit 1

demo:
	$(PYTHON) $(ROOT)/scripts/demo_phase2.py

logs:
	docker compose logs -f --tail=200

down:
	docker compose down

logs-api:
	docker compose logs -f api
