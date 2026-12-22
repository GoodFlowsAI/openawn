.PHONY: dev db stop test lint eval

# Start the database, then the API with live reload
dev: db
	cd apps/api && uv sync && uv run uvicorn app.main:app --reload

db:
	docker compose up -d db

stop:
	docker compose down

test:
	cd apps/api && uv run pytest

lint:
	cd apps/api && uv run ruff check .

eval:
	@echo "The evaluation set arrives in week 2. See eval/README.md."
