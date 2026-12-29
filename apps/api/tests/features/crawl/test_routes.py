"""POST /agents/{id}/resync, GET /agents/{id}/pages and the counts on GET /agents/{id},
on the local test Postgres, after a real import of the fixture site."""

import uuid
from collections.abc import AsyncIterator

import httpx2
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.features.agents.app.dependencies import agent_repo, settings, url_check
from app.features.agents.repo.agent_repo import SqlAgentRepo
from app.features.crawl.app.agents_link import AgentsThroughUsecases
from app.features.crawl.app.dependencies import agents_port, page_repo
from app.features.crawl.app.jobs import crawl_site_handler
from app.features.crawl.repo.page_repo import SqlPageRepo
from app.main import app
from app.rag.embeddings.fake import FakeEmbedder
from app.worker.app.dependencies import job_repo
from app.worker.repo.job_repo import SqlJobRepo
from app.worker.usecases.run_next_job import run_next_job
from tests.database.setup_db import TEST_DATABASE_URL
from tests.features.agents.fake_agent_repo import allow_every_url
from tests.features.crawl.school_site import school_site


@pytest.fixture
async def sessions(db: Session) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(TEST_DATABASE_URL)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


@pytest.fixture
async def client(sessions: async_sessionmaker[AsyncSession]) -> AsyncIterator[httpx2.AsyncClient]:
    app.dependency_overrides[agent_repo] = lambda: SqlAgentRepo(sessions)
    app.dependency_overrides[agents_port] = lambda: AgentsThroughUsecases(SqlAgentRepo(sessions))
    app.dependency_overrides[page_repo] = lambda: SqlPageRepo(sessions)
    app.dependency_overrides[job_repo] = lambda: SqlJobRepo(sessions)
    app.dependency_overrides[url_check] = lambda: allow_every_url
    app.dependency_overrides[settings] = lambda: Settings("unused", "fake/1024")
    transport = httpx2.ASGITransport(app=app)
    async with httpx2.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


async def run_worker_once(sessions: async_sessionmaker[AsyncSession]) -> None:
    handler = crawl_site_handler(
        sessions, make_embedder=lambda model: FakeEmbedder(), trusted_hosts=frozenset({"127.0.0.1"})
    )
    assert await run_next_job(SqlJobRepo(sessions), {"crawl_site": handler}, "worker-1")


@pytest.mark.anyio
async def test_import_then_list_pages_then_resync(
    client: httpx2.AsyncClient, sessions: async_sessionmaker[AsyncSession]
) -> None:
    with school_site(pages=12, awkward=True) as fixture:
        created = (await client.post("/agents", json={"site_url": fixture.url})).json()
        agent_id = created["agent_id"]
        await run_worker_once(sessions)

        agent = (await client.get(f"/agents/{agent_id}")).json()
        assert agent["status"] == "ready"
        assert agent["pages"]["indexed"] == 13
        assert (agent["pages"]["skipped"], agent["pages"]["failed"]) == (4, 1)
        assert agent["pages"]["chunks"] >= 13

        pages = (await client.get(f"/agents/{agent_id}/pages")).json()
        assert pages[0]["url"] == fixture.url + "/"
        assert pages[0]["title"] == "Home | Green Valley School"
        gone = next(page for page in pages if page["url"].endswith("/gone"))
        assert (gone["status"], gone["reason"], gone["http_status"]) == ("failed", "http 404", 404)

        first = await client.post(f"/agents/{agent_id}/resync")
        second = await client.post(f"/agents/{agent_id}/resync")
        assert first.status_code == 202
        assert first.json() == second.json()  # the second click gets the same job
        assert first.json()["job_id"] != created["job_id"]

        await run_worker_once(sessions)
        job = (await client.get(f"/jobs/{first.json()['job_id']}")).json()
        assert job["status"] == "done"
        assert job["progress"]["pages_indexed"] == 13


@pytest.mark.anyio
async def test_unknown_agents_get_404(client: httpx2.AsyncClient) -> None:
    unknown = uuid.uuid4()
    assert (await client.post(f"/agents/{unknown}/resync")).status_code == 404
    assert (await client.get(f"/agents/{unknown}/pages")).status_code == 404
