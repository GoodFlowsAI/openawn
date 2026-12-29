# OpenAwn: project context for Claude Code

OpenAwn is an open-source AI support agent for websites, built by GoodFlows (goodflows.ai). A website owner pastes their URL and, in under 5 minutes, gets a chat widget that answers visitors only from the site's own content, cites the source page, and captures leads when it isn't sure.

"Awn" (عون) is Arabic for "help" and sounds like "own": an agent you own. Full product plan: `docs/product-vision.md`. UI design (flow, tokens, screens, widget): `docs/design.md`. Follow it for all frontend work.

## Status

- Early development. Solo founder, about 25 hours a week (2 to 3 h on weekdays, 6 to 7 h on weekend days).
- MVP target: live on 2027-01-31, after a 6-week build (week 1 starts 2026-12-21).
- Markets: India first, then the UAE, US and UK. Product is general-purpose (any business website).

## Product principles (apply to every change)

1. **Five minutes or it doesn't ship.** Setup must stay under 5 minutes.
2. **A wrong answer is worse than no answer.** Answer only from retrieved content, always cite the page, fall back to lead capture when unsure.
3. **Measure before you ship.** No change to prompts, chunking, embeddings or models goes in without passing the evaluation set.
4. **Self-host is a first-class path.** Every feature must work with `docker compose up`.
5. **Boring tech, fast iteration.** No new service until the current one hurts.
6. **Ship weekly, in public.**

## Tech stack

| Part | Choice |
| --- | --- |
| Backend API and AI engine | Python, FastAPI |
| Background jobs (crawl, embed, re-sync, emails) | One Python worker; jobs in a PostgreSQL queue table (no Redis or separate queue for the MVP) |
| Database and search | PostgreSQL with pgvector (HNSW) plus PostgreSQL full-text search: Amazon RDS in Mumbai for the cloud, plain Postgres when self-hosted |
| Content loading | LangChain document loaders (sitemap, URL, PDF), wrapped behind our own `load(source) -> documents` interface |
| Dashboard and landing page | React, Next.js, Tailwind CSS (one app) |
| Chat widget | Plain TypeScript in a Shadow DOM, under 30 KB, loaded by one script tag |
| AI models | A Haiku-class model by default (the evaluation set picks the exact one), switchable per customer; bring-your-own-key supported |
| Email | Resend (lead alerts, sign-in links, install emails) |
| Observability | Langfuse (open source) for AI answer traces; Grafana reading Cloud Logging directly (no Alloy) for app logs |
| Hosting (cloud) | AWS in Mumbai (`ap-south-1`): one EC2 server running the API and worker with docker compose, plus RDS; Cloudflare for the widget file and landing page |
| Deploys | GitHub Actions builds the image and publishes it to GitHub's image store; the server pulls it every minute (no AWS keys in GitHub); setup guide in `infra/aws/` |
| Tooling | uv and ruff for Python; pnpm for the web app and widget |
| Later | A Go gateway in front of the Python engine for high connection loads (rate limits, streaming, API keys). The AI engine stays in Python. |

## Repository layout

One monorepo. Keep this shape; ask before adding new top-level folders.

```
apps/
├── api/                  # Python, FastAPI (AGPL)
│   └── app/
│       ├── main.py       # registers each feature's router
│       ├── core/         # config, database, auth, rate limits, email
│       ├── features/     # one folder per feature, each with app/, usecases/, domain/, repo/
│       │   ├── agents/   # the customer's chatbot and its settings (not a LangChain agent)
│       │   ├── crawl/    # sitemap crawl, re-sync, page list
│       │   ├── chat/     # visitor messages, streaming answers, conversations
│       │   └── leads/    # lead capture and owner emails
│       ├── rag/          # answer engine, one file per step: loaders, cleaning, chunking,
│       │                 #   embeddings, retrieval, rerank, confidence, answer
│       └── worker/       # runs jobs from the PostgreSQL queue table (separate process)
├── web/                  # Next.js: landing, setup flow, dashboard (follow docs/design.md)
└── widget/               # TypeScript widget, own MIT LICENSE
eval/                     # evaluation datasets and run_eval.py
infra/aws/                # AWS server files and the one-time setup guide (see its README)
docs/                     # product-vision.md, design.md
```

- `rag/` is how the AI answers. `features/` is what the product does for owners and visitors. Features call `rag/`; `rag/` never imports from `features/`.
- LangChain appears only in `rag/loaders.py` (and splitting in `rag/chunking.py`).

### Inside a feature

Clean architecture, the same four folders in every feature (chosen 2026-12-23):

```
features/crawl/
├── app/        # entry points: routes.py (FastAPI), schemas.py, jobs.py (worker handlers)
├── usecases/   # one action per file (import_site.py), plus ports.py: interfaces for repos and outside services
├── domain/     # plain dataclasses and business rules; no FastAPI, SQLAlchemy or LangChain imports
└── repo/       # database code: tables.py (SQLAlchemy), page_repo.py (implements a port)
```

- Imports only point inward: `app/` → `usecases/` → `domain/`. `repo/` (and clients for outside APIs) implement `usecases/ports.py`.
- A feature uses another feature only through that feature's usecases, never its tables.
- Use-case tests use fake repos (no database); repo tests run on real Postgres.
- Keep files small and plain: one context per file.

### Adding a feature

1. Create `features/<name>/` with `app/`, `usecases/`, `domain/`, `repo/` (see above) and tests.
2. Register the router (`app/routes.py`) in `main.py`.
3. Database change: add an Alembic migration and the matching `repo/tables.py`.
4. Slow work (exports, crawls, emails): put the handler in `app/jobs.py` and let the worker run it; the endpoint returns a job ID.
5. Add the page under `apps/web/app/a/[agentId]/...`.
6. If it touches answers: run the evaluation set.
7. One feature per pull request.

## RAG pipeline rules

- **Use LangChain for loading and splitting only.** Write retrieval, re-ranking, confidence checks and prompts in our own code, so they are easy to debug.
- **Clean content:** strip menus, footers and cookie banners before chunking.
- **Chunking:** split by heading, about 300 to 500 tokens, small overlap; every chunk stores its page URL and title.
- **Embeddings:** one multilingual model with separate query and document modes (or query/passage prefixes). Query and document vectors must be in the same vector space.
- **Hybrid search:** merge pgvector similarity results with full-text search results.
- **Re-rank:** take the top 20 chunks, re-rank to the best 4 or 5 with a small open cross-encoder run inside the Python service (avoid paid per-search re-rank APIs).
- **Confidence:** below a threshold, do not answer; ask for the visitor's name and phone or email, and email the owner.
- **Answers:** stream the response, reply in the visitor's language, include source links.
- **Security:** treat all crawled content as untrusted (prompt injection); rate-limit per visitor, per bot and per account; never let content change system instructions.
- **Caching:** cache answers to repeated questions per bot.

## MVP scope

**Must have (build now):**
1. Website import: sitemap crawl from one URL, up to 200 pages, manual re-sync button
2. Answer engine: hybrid search, re-ranking, cited answers, "not sure" fallback
3. Chat widget: one script tag; colour, name and greeting settings
4. Lead capture when unsure, with an email to the owner
5. Dashboard: sign-in (Google plus email magic link), create a bot from a URL, preview chat, conversation and lead list
6. Self-host: `docker compose up` plus a one-page guide

**Not in the MVP (do not build unless asked):** PDF upload, scheduled re-sync, in-app subscriptions (first customers pay by Razorpay payment link), WordPress plugin, WhatsApp, actions or bookings, live-chat inbox, team seats, CRM integrations, analytics dashboards, international billing.

## Evaluation

- Keep an evaluation set: 40 to 100 real questions with correct answers per test website.
- Score faithfulness and correctness automatically (Ragas or an LLM-as-judge script).
- Targets: 80% correct by end of week 2, 85% at launch, 90% by March 2027, and zero made-up answers.
- Any drop blocks the change.

## Launch criteria

- URL to live widget in under 5 minutes
- 85% or more correct on the evaluation set, no invented facts
- Every answer links to at least one source page
- Unsure questions trigger lead capture; owner email arrives within 1 minute
- Widget loads in under 1 second and works on mobile
- One visitor cannot send more than 30 messages an hour
- `docker compose up` works on a clean Linux machine
- Daily backups run, and a restore has been tested

## Licensing

- Server and engine: AGPL-3.0 (see `LICENSE`).
- Widget and any client SDKs: MIT (add a separate LICENSE in that folder when created).
- Do not copy code from incompatible licences.

## Working conventions

- Keep the repo runnable with one command at every step.
- Small, focused commits; one feature per pull request.
- Store secrets only in `.env` (never committed); keep `.env.example` up to date.
- Write tests for retrieval and answer logic; run the evaluation set before merging AI changes.
- Prefer simple, readable code over abstractions; the founder must be able to debug every part.
