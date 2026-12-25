"""POST /agents to GET /jobs/{id} with the real repos, on the local test Postgres."""

from collections.abc import AsyncIterator

import httpx2
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.features.agents.app.dependencies import agent_repo, settings, url_check
from app.features.agents.repo.agent_repo import SqlAgentRepo
from app.features.crawl.app.agents_link import AgentsThroughUsecases
from app.features.crawl.app.dependencies import agents_port, page_repo
from app.features.crawl.repo.page_repo import SqlPageRepo
from app.main import app
from app.worker.app.dependencies import job_repo
from app.worker.repo.job_repo import SqlJobRepo
from tests.database.setup_db import TEST_DATABASE_URL
from tests.features.agents.fake_agent_repo import allow_every_url


@pytest.fixture
async def client(db: Session) -> AsyncIterator[httpx2.AsyncClient]:
    """`db` empties the tables first."""
    engine = create_async_engine(TEST_DATABASE_URL)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    app.dependency_overrides[agent_repo] = lambda: SqlAgentRepo(sessions)
    app.dependency_overrides[job_repo] = lambda: SqlJobRepo(sessions)
    app.dependency_overrides[url_check] = lambda: allow_every_url
    app.dependency_overrides[page_repo] = lambda: SqlPageRepo(sessions)
    app.dependency_overrides[agents_port] = lambda: AgentsThroughUsecases(SqlAgentRepo(sessions))
    app.dependency_overrides[settings] = lambda: Settings("unused", "voyage-4/1024")
    transport = httpx2.ASGITransport(app=app)
    async with httpx2.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()
    await engine.dispose()


@pytest.mark.anyio
async def test_create_an_agent_and_follow_its_job(client: httpx2.AsyncClient, db: Session) -> None:
    response = await client.post("/agents", json={"site_url": "https://Example.com"})
    assert response.status_code == 202
    body = response.json()

    row = db.execute(
        text("SELECT site_url, status, embedding_model FROM agents WHERE id = :id"),
        {"id": body["agent_id"]},
    ).one()
    assert tuple(row) == ("https://example.com/", "importing", "voyage-4/1024")

    job = (await client.get(f"/jobs/{body['job_id']}")).json()
    assert (job["kind"], job["status"], job["attempts"]) == ("crawl_site", "queued", 0)
    assert job["agent_id"] == body["agent_id"]

    agent = (await client.get(f"/agents/{body['agent_id']}")).json()
    assert agent["status"] == "importing"
