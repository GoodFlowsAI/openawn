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


@pytest.mark.anyio
async def test_name_only_when_empty(agent_repo: SqlAgentRepo) -> None:
    agent = await agent_repo.add("https://example.com/", "voyage-4/1024")
    await agent_repo.set_name_if_empty(agent.id, "Green Valley School")
    await agent_repo.set_name_if_empty(agent.id, "Something else")
    stored = await agent_repo.get(agent.id)
    assert stored is not None
    assert stored.name == "Green Valley School"


@pytest.mark.anyio
async def test_finish_sync_records_the_time_only_when_ready(agent_repo: SqlAgentRepo) -> None:
    ready = await agent_repo.add("https://example.com/", "voyage-4/1024")
    failed = await agent_repo.add("https://empty.example/", "voyage-4/1024")
    await agent_repo.finish_sync(ready.id, "ready")
    await agent_repo.finish_sync(failed.id, "failed")
    stored_ready, stored_failed = await agent_repo.get(ready.id), await agent_repo.get(failed.id)
    assert stored_ready is not None and stored_failed is not None
    assert (stored_ready.status, stored_failed.status) == ("ready", "failed")
    assert stored_ready.last_synced_at is not None
    assert stored_failed.last_synced_at is None
