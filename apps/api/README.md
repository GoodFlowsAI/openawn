# OpenAwn API

Python and FastAPI. Holds the API, the background worker and the answer engine. Licence: AGPL-3.0 (see the root `LICENSE`).

```
app/
├── main.py      # entry point; registers each feature's router
├── core/        # config, database, auth, rate limits, email
├── features/    # one folder per feature: agents, crawl, chat, leads
├── rag/         # the answer engine, one file per step
└── worker/      # background jobs from the PostgreSQL queue table
migrations/      # Alembic
tests/
```

## Run it

```bash
uv sync
uv run uvicorn app.main:app --reload   # http://localhost:8000/health
uv run pytest
uv run ruff check .
```

Or from the repo root: `make dev`, `make test`, `make lint`.
