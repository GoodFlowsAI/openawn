"""Content tables: agents, pages, chunks and the jobs queue.

Revision ID: 0001
Revises:
Create Date: 2026-12-23
"""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # pgvector: the halfvec type and the HNSW index.
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    # One row per customer chatbot.
    op.execute("""
        CREATE TABLE agents (
            id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            site_url        text NOT NULL,
            name            text,
            status          text NOT NULL DEFAULT 'importing'
                            CHECK (status IN ('importing', 'ready', 'failed')),
            page_limit      int NOT NULL DEFAULT 200,
            embedding_model text NOT NULL,
            last_synced_at  timestamptz,
            created_at      timestamptz NOT NULL DEFAULT now(),
            updated_at      timestamptz NOT NULL DEFAULT now()
        )
    """)

    # One row per page of the agent's website. The unique (agent_id, url) also
    # serves as the index for "all pages of this agent".
    op.execute("""
        CREATE TABLE pages (
            id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            agent_id        uuid NOT NULL REFERENCES agents (id) ON DELETE CASCADE,
            url             text NOT NULL,
            title           text,
            status          text NOT NULL
                            CHECK (status IN ('indexed', 'skipped', 'failed')),
            reason          text,
            http_status     int,
            sitemap_lastmod timestamptz,
            content         text,
            content_hash    text,
            chunk_count     int NOT NULL DEFAULT 0,
            fetched_at      timestamptz,
            created_at      timestamptz NOT NULL DEFAULT now(),
            UNIQUE (agent_id, url)
        )
    """)

    # One row per searchable piece of a page.
    # search_text uses the 'simple' config: no stemming, so it treats every
    # language the same (Postgres has no Malayalam config, for example).
    # Title and heading get weight A, so a match there ranks above one in the text.
    op.execute("""
        CREATE TABLE chunks (
            id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            agent_id    uuid NOT NULL REFERENCES agents (id) ON DELETE CASCADE,
            page_id     uuid NOT NULL REFERENCES pages (id) ON DELETE CASCADE,
            position    int NOT NULL,
            url         text NOT NULL,
            title       text NOT NULL,
            heading     text,
            content     text NOT NULL,
            token_count int NOT NULL,
            embedding   halfvec(1024) NOT NULL,
            search_text tsvector GENERATED ALWAYS AS (
                setweight(to_tsvector('simple', title), 'A')
                || setweight(to_tsvector('simple', coalesce(heading, '')), 'A')
                || setweight(to_tsvector('simple', content), 'B')
            ) STORED,
            created_at  timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX chunks_agent_id_idx ON chunks (agent_id)")
    op.execute("CREATE INDEX chunks_page_id_idx ON chunks (page_id)")
    op.execute(
        "CREATE INDEX chunks_embedding_idx ON chunks USING hnsw (embedding halfvec_cosine_ops)"
    )
    op.execute("CREATE INDEX chunks_search_text_idx ON chunks USING gin (search_text)")

    # The work queue. The worker claims queued jobs with FOR UPDATE SKIP LOCKED.
    op.execute("""
        CREATE TABLE jobs (
            id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            kind         text NOT NULL,
            agent_id     uuid REFERENCES agents (id) ON DELETE CASCADE,
            payload      jsonb NOT NULL DEFAULT '{}',
            status       text NOT NULL DEFAULT 'queued'
                         CHECK (status IN ('queued', 'running', 'done', 'failed')),
            attempts     int NOT NULL DEFAULT 0,
            max_attempts int NOT NULL DEFAULT 3,
            run_after    timestamptz NOT NULL DEFAULT now(),
            locked_by    text,
            heartbeat_at timestamptz,
            progress     jsonb NOT NULL DEFAULT '{}',
            error        text,
            started_at   timestamptz,
            finished_at  timestamptz,
            created_at   timestamptz NOT NULL DEFAULT now()
        )
    """)
    # The worker's lookup: the oldest queued job that is due.
    op.execute("CREATE INDEX jobs_queued_idx ON jobs (run_after, id) WHERE status = 'queued'")
    # One agent never has two active jobs of the same kind (for example two crawls).
    op.execute("""
        CREATE UNIQUE INDEX jobs_one_active_per_agent_idx ON jobs (agent_id, kind)
        WHERE status IN ('queued', 'running')
    """)
    # Finds an agent's jobs, including when the agent is deleted.
    op.execute("CREATE INDEX jobs_agent_id_idx ON jobs (agent_id)")


def downgrade() -> None:
    op.execute("DROP TABLE jobs")
    op.execute("DROP TABLE chunks")
    op.execute("DROP TABLE pages")
    op.execute("DROP TABLE agents")
    # The vector extension stays installed; the upgrade's IF NOT EXISTS
    # makes it safe to run again.
