"""Fixtures for tests that need a real Postgres with pgvector.

The schema is rebuilt from the migrations once per test run (all the way down,
then up), and every test starts with empty tables.
"""

from collections.abc import Iterator

import pytest
from alembic import command
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session

from tests.database.setup_db import TEST_DATABASE_URL, alembic_config, create_test_database


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    create_test_database()
    command.downgrade(alembic_config(), "base")
    command.upgrade(alembic_config(), "head")
    engine = create_engine(TEST_DATABASE_URL)
    yield engine
    engine.dispose()


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    with engine.connect() as connection:
        connection.execute(text("TRUNCATE agents, pages, chunks, jobs RESTART IDENTITY CASCADE"))
        connection.commit()
    with Session(engine) as session:
        yield session


@pytest.fixture
def anyio_backend() -> str:
    """Async tests (marked @pytest.mark.anyio) run on asyncio, like the app."""
    return "asyncio"
