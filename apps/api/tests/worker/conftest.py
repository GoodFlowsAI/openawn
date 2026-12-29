"""Fixtures for the worker tests that use the real Postgres queue."""

from collections.abc import AsyncIterator

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session

from app.worker.repo.job_repo import SqlJobRepo
from tests.database.setup_db import TEST_DATABASE_URL


@pytest.fixture
async def job_repo(db: Session) -> AsyncIterator[SqlJobRepo]:
    """The queue on the test database. `db` empties the tables first."""
    engine = create_async_engine(TEST_DATABASE_URL)
    yield SqlJobRepo(async_sessionmaker(engine, expire_on_commit=False))
    await engine.dispose()
