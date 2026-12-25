from alembic import command
from sqlalchemy import Engine, inspect, text

from tests.database.setup_db import alembic_config

CONTENT_TABLES = {"agents", "pages", "chunks", "jobs"}


def table_names(engine: Engine) -> set[str]:
    return set(inspect(engine).get_table_names())


def index_definitions(engine: Engine, table: str) -> dict[str, str]:
    with engine.connect() as connection:
        rows = connection.execute(
            text("SELECT indexname, indexdef FROM pg_indexes WHERE tablename = :table"),
            {"table": table},
        )
        return {name: definition for name, definition in rows}


def test_migration_goes_down_and_up(engine: Engine) -> None:
    command.downgrade(alembic_config(), "base")
    assert table_names(engine) & CONTENT_TABLES == set()

    command.upgrade(alembic_config(), "head")
    assert CONTENT_TABLES <= table_names(engine)


def test_chunks_have_a_vector_index_and_a_text_index(engine: Engine) -> None:
    indexes = index_definitions(engine, "chunks")

    assert "USING hnsw (embedding halfvec_cosine_ops)" in indexes["chunks_embedding_idx"]
    assert "USING gin (search_text)" in indexes["chunks_search_text_idx"]


def test_jobs_have_the_queue_indexes(engine: Engine) -> None:
    indexes = index_definitions(engine, "jobs")

    assert "WHERE (status = 'queued'::text)" in indexes["jobs_queued_idx"]
    assert "CREATE UNIQUE INDEX" in indexes["jobs_one_active_per_agent_idx"]
