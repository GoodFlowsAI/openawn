.PHONY: dev worker db migrate stop test lint eval bench up

# Start the database, apply migrations, then the API with live reload
dev: migrate
	cd apps/api && uv run uvicorn app.main:app --reload

# Start the background worker: runs jobs from the jobs table (Ctrl+C to stop)
worker: migrate
	cd apps/api && uv run python -m app.worker

# Start the local Postgres (with pgvector) and wait until it is ready
db:
	docker compose up -d --wait db

# Apply database migrations to DATABASE_URL (default: the local database)
migrate: db
	cd apps/api && uv sync && uv run alembic upgrade head

stop:
	docker compose down

# Everything in Docker: database, migrations, API (http://localhost:8000) and worker
up:
	docker compose up -d --build --wait

# Time an import of one site, stage by stage, without saving it:
#   make bench URL=https://example.com                       (fake vectors, no cost)
#   make bench URL=https://example.com EMBED=voyage-4/1024   (real Voyage calls, paid)
EMBED ?= fake/1024
bench:
	cd apps/api && uv run python -m scripts.bench_import $(URL) --embed $(EMBED)

# The tests use their own database (openawn_test) on the local Postgres
test: db
	cd apps/api && uv run pytest

lint:
	cd apps/api && uv run ruff check . && uv run ruff format --check .

eval:
	@echo "The evaluation set arrives in week 2. See eval/README.md."
