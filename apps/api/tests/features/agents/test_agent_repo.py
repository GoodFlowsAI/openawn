"""SqlAgentRepo on the local test Postgres."""

import uuid
from collections.abc import AsyncIterator

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session

from app.features.agents.repo.agent_repo import SqlAgentRepo
from tests.database.setup_db import TEST_DATABASE_URL


@pytest.fixture
async def agent_repo(db: Session) -> AsyncIterator[SqlAgentRepo]:
    """`db` empties the tables first."""
    engine = create_async_engine(TEST_DATABASE_URL)
    yield SqlAgentRepo(async_sessionmaker(engine, expire_on_commit=False))
    await engine.dispose()


@pytest.mark.anyio
async def test_add_fills_in_the_defaults(agent_repo: SqlAgentRepo) -> None:
    agent = await agent_repo.add("https://example.com/", "voyage-4/1024")
    assert agent.status == "importing"
    assert agent.page_limit == 200
    assert agent.name is None
    assert agent.last_synced_at is None
    assert agent.created_at is not None
    assert await agent_repo.get(agent.id) == agent


@pytest.mark.anyio
async def test_set_status(agent_repo: SqlAgentRepo) -> None:
    agent = await agent_repo.add("https://example.com/", "voyage-4/1024")
    await agent_repo.set_status(agent.id, "failed")
    stored = await agent_repo.get(agent.id)
    assert stored is not None
    assert stored.status == "failed"


@pytest.mark.anyio
async def test_unknown_agent(agent_repo: SqlAgentRepo) -> None:
    assert await agent_repo.get(uuid.uuid4()) is None
