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
scripts/         # bench_import.py: time an import, stage by stage
tests/
├── database/    # tests that run on a real Postgres with pgvector
├── features/    # agents and crawl: use cases, repos, routes
├── rag/         # loaders, cleaning, chunking, embeddings
├── scripts/     # the benchmark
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

## Self-host with Docker

From the repo root, on any machine with Docker:

```bash
cp .env.example .env        # then set EMBEDDING_API_KEY (Voyage) and POSTGRES_PASSWORD
docker compose up -d --build --wait
curl http://localhost:8000/health
```

This starts Postgres with pgvector, applies the migrations, then runs the API on port 8000
and the worker. One image (`apps/api/Dockerfile`) serves all three; the token file for
chunking is inside it, so containers need no download at start. `DB_PORT` and `API_PORT`
in `.env` change the ports on your machine.

**The password.** Choose `POSTGRES_PASSWORD` before the first start, with letters and digits
only (`openssl rand -hex 24` makes a good one), and put the same one in `DATABASE_URL`.
Postgres reads it only when it creates the database, so changing `.env` later has no effect.

**Putting it online.** Both ports answer only on the machine itself. To serve the API to
the internet, run a web server with HTTPS on the same machine and point it at port 8000.
With [Caddy](https://caddyserver.com), the whole config is:

```
api.example.com {
    reverse_proxy 127.0.0.1:8000
}
```

Never open the database port to the internet.

Without a Voyage key, set `EMBEDDING_MODEL=fake/1024` to try the import end to end: pages
are fetched, cleaned and saved, but the vectors mean nothing, so only full-text search
finds answers. Don't use it for a real site.

## Benchmark an import

```bash
make bench URL=https://example.com                       # fake vectors, no cost
make bench URL=https://example.com EMBED=voyage-4/1024   # real Voyage calls (paid)
```

It prints the time for each stage (find pages, fetch, clean, chunk, embed) and the page,
chunk and token counts. It saves nothing.
