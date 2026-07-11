.PHONY: help install lint test corpus compose-up compose-up-neo4j compose-down compose-reset tf-fmt tf-validate infra-plan e2e

help:
	@awk 'BEGIN {FS = ":.*##"} /^[a-zA-Z0-9_-]+:.*##/ {printf "%-20s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install: ## Install locked Python and web dependencies
	uv sync --frozen
	@if [ -d web ]; then npm --prefix web ci; fi

lint: ## Run formatting and static checks
	uv run ruff format --check .
	uv run ruff check .
	uv run ty check src

test: ## Run backend unit and integration tests
	uv run pytest -q

corpus: ## Regenerate and verify the deterministic mock corpus
	uv run python scripts/generate_corpus.py --clean
	uv run python scripts/verify_corpus.py

compose-up: ## Start the supported local stack (Postgres graph fallback)
	docker compose up --build -d

compose-up-neo4j: ## Start local stack with the optional Neo4j projection
	GRAPH_BACKEND=neo4j docker compose --profile neo4j up --build -d

compose-down: ## Stop local services
	docker compose down

compose-reset: ## Delete local volumes (mock data only)
	docker compose down --volumes --remove-orphans

tf-fmt: ## Check Terraform formatting
	terraform -chdir=infra/bootstrap fmt -check -recursive
	terraform -chdir=infra/terraform fmt -check -recursive

tf-validate: ## Validate bootstrap and application Terraform
	./scripts/validate-infra.sh

infra-plan: ## Produce a local Terraform plan (requires backend and tfvars)
	terraform -chdir=infra/terraform plan -out=tfplan

e2e: ## Run Playwright tests against an already-running stack
	npm --prefix e2e ci
	npm --prefix e2e test
