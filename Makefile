# CAMPUSGUARD developer entry points (Docker plan section 8).
# The full stack is http://localhost:8080 after `make up`.

COMPOSE ?= docker compose

.PHONY: help up down logs seed reset test lint guardrails smoke

help:
	@echo "make up          build and start the stack in the background"
	@echo "make down        stop the stack (keeps the data volume)"
	@echo "make logs        follow both services"
	@echo "make seed        development seed (explicit; never automatic)"
	@echo "make reset       drop the volume and rebuild (development only)"
	@echo "make test        backend pytest and frontend vitest"
	@echo "make lint        ruff and eslint"
	@echo "make guardrails  G7, G8, G9 checks"
	@echo "make smoke       HTTP checks against http://localhost:8080"

up:
	$(COMPOSE) up --build -d

down:
	$(COMPOSE) down

logs:
	$(COMPOSE) logs -f

seed:
	$(COMPOSE) run --rm backend python -m app.seed

reset:
	@if ! grep -qE '^APP_ENV=development' .env 2>/dev/null; then \
		echo "reset refuses: set APP_ENV=development in .env" >&2; exit 1; \
	fi
	$(COMPOSE) down -v
	$(COMPOSE) up --build -d
	$(COMPOSE) run --rm backend python -m app.seed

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
