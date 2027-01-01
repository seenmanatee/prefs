# prefs: one entry point for every workflow. Run `make` to list targets.
# CI calls the same targets, so "works locally" and "works in CI" match.

SHELL := /bin/bash
.DEFAULT_GOAL := help

# Load .env (if present) and export its variables to every recipe.
-include .env
export

API := apps/api
UV := uv run --directory $(API)

.PHONY: help setup services dev api web test test-api test-web test-integration lint lint-api lint-web format gen contract check eval down migrate e2e

help: ## List targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

setup: ## Install all dependencies and create .env
	@test -f .env || (cp .env.example .env && echo "Created .env from .env.example")
	uv sync --directory $(API) --locked
	pnpm install --frozen-lockfile

services: ## Start Redis, Phoenix and Supabase (needs Docker running)
	@docker info >/dev/null 2>&1 || (echo "Docker is not running: open Docker Desktop first" && exit 1)
	docker compose up -d --wait
	pnpm exec supabase start
	python3 scripts/wait_for_auth_templates.py

migrate: ## Apply database migrations (Alembic) to DATABASE_URL
	$(UV) alembic upgrade head

dev: services migrate ## Start services, migrate, then the API (:8000) and web (:3000)
	pnpm exec concurrently --kill-others --names api,web --prefix-colors blue,magenta \
		"$(MAKE) --no-print-directory api" "$(MAKE) --no-print-directory web"

api: ## Run only the API, with reload
	$(UV) uvicorn prefs.main:create_app --factory --reload --host 127.0.0.1 --port 8000

web: ## Run only the web app
	pnpm --filter web dev

test: test-api test-web ## Unit tests (API and web)

test-api: ## API unit tests with coverage
	$(UV) pytest --cov --cov-report=term-missing:skip-covered

test-web: ## Web unit tests
	pnpm --filter web test

e2e: ## Browser journeys against the real stack (run `make services migrate` first)
	pnpm --filter web exec playwright test

test-integration: ## API tests against real Postgres and Redis containers
	$(UV) pytest -m integration

lint: lint-api lint-web ## Ruff, mypy, ESLint and TypeScript

lint-api: ## Ruff and mypy
	$(UV) ruff check .
	$(UV) ruff format --check .
	$(UV) mypy

lint-web: ## ESLint and TypeScript (web and generated client)
	pnpm --filter web lint
	pnpm --filter web typecheck
	pnpm --filter @prefs/api-client typecheck

format: ## Auto-format Python
	$(UV) ruff format .
	$(UV) ruff check --fix .

gen: ## Export openapi.json from the API and regenerate the TypeScript client
	$(UV) python scripts/export_openapi.py ../../packages/api-client/openapi.json
	pnpm --filter @prefs/api-client generate

contract: gen ## Fail if the generated client is out of date
	@git diff --exit-code --stat -- packages/api-client \
		|| (echo "::error::Generated client is stale. Run 'make gen' and commit the result." && exit 1)

check: lint test contract ## Everything CI checks, except integration tests and Docker builds

eval: ## AI evals (from Phase 4)
	@echo "No evals yet: they arrive with the first AI feature in Phase 4."

down: ## Stop all local services
	-pnpm exec supabase stop
	docker compose down
