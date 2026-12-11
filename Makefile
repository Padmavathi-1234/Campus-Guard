# CAMPUSGUARD developer entry points (Docker plan section 8).
# The full stack is http://localhost:8080 after `make up`.

COMPOSE ?= docker compose

.PHONY: help up down logs seed reset test lint guardrails smoke retry-run offline-check seed-check fault-check demo-api

help:
	@echo "make up             build and start the stack in the background"
	@echo "make down           stop the stack (keeps the data volume)"
	@echo "make logs           follow both services"
	@echo "make seed           development seed (explicit; never automatic)"
	@echo "make reset          drop the volume and rebuild (development only)"
	@echo "make test           backend pytest and frontend vitest"
	@echo "make lint           ruff and eslint"
	@echo "make guardrails     G7, G8, G9 checks"
	@echo "make smoke          HTTP checks against http://localhost:8080"
	@echo "make retry-run      process due delivery retries once"
	@echo "make offline-check  verify stack runs with internal-only Docker network"
	@echo "make seed-check     verify production refuses seed, missing secret, and fault injection"
	@echo "make fault-check    verify development fault injection -> DLQ -> redrive"
	@echo "make demo-api       run the 15-step API demo script against http://localhost:8080/api"

up:
	$(COMPOSE) up --build -d

down:
	$(COMPOSE) down

logs:
	$(COMPOSE) logs -f

seed:
	$(COMPOSE) run --rm backend python -m app.seed

reset:
	bash scripts/reset_db.sh

test:
	$(COMPOSE) --profile tools run --rm backend-dev pytest -q
	cd frontend && npm test -- --run

lint:
	cd backend && python -m ruff check .
	cd frontend && npm run lint

guardrails:
	bash scripts/check_guardrails.sh

smoke:
	bash scripts/smoke.sh

retry-run:
	$(COMPOSE) run --rm backend python -m app.services.retry

offline-check:
	bash scripts/offline_check.sh

seed-check:
	bash scripts/seed_check.sh

fault-check:
	bash scripts/fault_inject_check.sh

demo-api:
	bash scripts/demo_api.sh
