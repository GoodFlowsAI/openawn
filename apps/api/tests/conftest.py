"""Fixtures for tests that need a real Postgres with pgvector.

The schema is rebuilt from the migrations once per test run (all the way down,
then up), and every test starts with empty tables.
"""

import os
from collections.abc import Iterator

import pytest
from alembic import command
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session

from tests.database.setup_db import TEST_DATABASE_URL, alembic_config, create_test_database

# The app's own engine (app/core/database.py) reads DATABASE_URL when first imported.
# Point it at the test database before any test imports the app, so a route or job
# that a test forgot to override can only ever reach openawn_test, never your local
# data or a DATABASE_URL in your shell.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL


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
        connection.execute(
            text(
                "TRUNCATE agents, pages, chunks, jobs, users, login_links RESTART IDENTITY CASCADE"
            )
        )
        connection.commit()
    with Session(engine) as session:
        yield session


@pytest.fixture
def anyio_backend() -> str:
    """Async tests (marked @pytest.mark.anyio) run on asyncio, like the app."""
    return "asyncio"
