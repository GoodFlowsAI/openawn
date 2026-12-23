# OpenAwn API

Python and FastAPI. Holds the API, the background worker and the answer engine. Licence: AGPL-3.0 (see the root `LICENSE`).

```
app/
├── main.py      # entry point; registers each feature's router
├── core/        # config, database, auth, rate limits, email
├── features/    # one folder per feature: agents, crawl, chat, leads;
│                #   each has app/, usecases/, domain/, repo/ (see CLAUDE.md)
├── rag/         # the answer engine, one file per step
└── worker/      # background jobs from the PostgreSQL queue table
migrations/      # Alembic, plain SQL (see migrations/README.md)
tests/
└── database/    # tests that run on a real Postgres with pgvector
```

## Database

| Table | One row is | Model |
| --- | --- | --- |
| `agents` | a customer's chatbot | `app/features/agents/repo/tables.py` |
| `pages` | a page of the agent's website | `app/features/crawl/repo/tables.py` |
| `chunks` | a searchable piece of a page: text, `halfvec(1024)` vector, full-text index | `app/features/crawl/repo/tables.py` |
| `jobs` | a background job in the queue | `app/worker/tables.py` |

The tables are created by `migrations/versions/0001_content_tables.py`.

## Run it

```bash
docker compose up -d --wait db           # from the repo root: Postgres with pgvector
uv sync
uv run alembic upgrade head              # create or update the tables
uv run uvicorn app.main:app --reload     # http://localhost:8000/health
uv run pytest                            # needs the database; uses its own openawn_test
uv run ruff check . && uv run ruff format --check .
```

Or from the repo root: `make dev`, `make test`, `make lint`, `make migrate`.
