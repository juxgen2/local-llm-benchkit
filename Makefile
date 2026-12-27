UV ?= uv
PYTHON ?= 3.12

.PHONY: help setup migrate test lint dev

help: ## Show available targets
	@printf '%s\n' '  setup    Create the local .venv (Python 3.12 via uv) and install locked dependencies' \
		'  migrate  Apply database migrations to head' \
		'  test     Run the offline test suite' \
		'  lint     Lint and check formatting with Ruff (app/, tests/, migrations/)' \
		'  dev      Run the app on http://127.0.0.1:8765 (run `make migrate` first)'

setup: ## Create the local .venv (Python 3.12 via uv) and install locked dependencies
	$(UV) sync --python $(PYTHON) --group dev

migrate: ## Apply database migrations to head
	$(UV) run alembic upgrade head

test: ## Run the offline test suite
	$(UV) run pytest -q

lint: ## Lint and check formatting with Ruff
	$(UV) run ruff check app tests migrations
	$(UV) run ruff format --check app tests migrations

dev: ## Run the app on http://127.0.0.1:8765 (run `make migrate` first)
	$(UV) run uvicorn app.main:app --host 127.0.0.1 --port 8765 --reload