# OpenAwn API

Python and FastAPI. Holds the API, the background worker and the answer engine. Licence: AGPL-3.0 (see the root `LICENSE`).

```
app/
├── main.py      # entry point; registers each feature's router
├── core/        # config, database, auth, rate limits, email
├── features/    # one folder per feature: agents, crawl, chat, leads;
│                #   each has app/, usecases/, domain/, repo/ (see CLAUDE.md)
├── rag/         # the answer engine, one file per step
└── worker/      # background jobs from the PostgreSQL queue table (same four folders)
migrations/      # Alembic, plain SQL (see migrations/README.md)
tests/
├── database/    # tests that run on a real Postgres with pgvector
└── worker/      # the queue and the worker loop
```

## Database

| Table | One row is | Model |
| --- | --- | --- |
| `agents` | a customer's chatbot | `app/features/agents/repo/tables.py` |
| `pages` | a page of the agent's website | `app/features/crawl/repo/tables.py` |
| `chunks` | a searchable piece of a page: text, `halfvec(1024)` vector, full-text index | `app/features/crawl/repo/tables.py` |
| `jobs` | a background job in the queue | `app/worker/repo/tables.py` |

The tables are created by `migrations/versions/0001_content_tables.py`.

## Background jobs

Slow work (crawl, embed, re-sync, emails) runs in the worker, a separate process.

1. A feature calls `enqueue_job(jobs, "crawl_site", agent_id, payload)` and returns the job id.
   An agent has at most one queued or running job of each kind.
2. The worker takes the oldest due job with `FOR UPDATE SKIP LOCKED`, so two workers never get
   the same job, and marks it `running`. It runs 2 jobs at a time and asks for more every second.
3. The handler for the job's kind runs (`app/worker/app/handlers.py`). A heartbeat is written
   every 30 s while it runs.
4. Success: `done`. Failure: queued again after 10 s, then 60 s; after the 3rd failed attempt
   it is `failed`, with the error kept.
5. A running job with no heartbeat for 2 minutes (its worker died) counts as a failed attempt
   and is queued again.

A job can run more than once (after a crash, or a retry), so every handler must be safe to repeat.

## Run it

```bash
docker compose up -d --wait db           # from the repo root: Postgres with pgvector
uv sync
uv run alembic upgrade head              # create or update the tables
uv run uvicorn app.main:app --reload     # http://localhost:8000/health
uv run python -m app.worker              # the background worker
uv run pytest                            # needs the database; uses its own openawn_test
uv run ruff check . && uv run ruff format --check .
```

Or from the repo root: `make dev`, `make worker`, `make test`, `make lint`, `make migrate`.
