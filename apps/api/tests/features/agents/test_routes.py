"""POST /agents, GET /agents/{id} and GET /jobs/{id} through the real app.

Repos are fakes here; test_routes_with_postgres.py runs the same flow on Postgres.
"""

import uuid
from collections.abc import AsyncIterator

import httpx2
import pytest

from app.core.config import Settings
from app.features.agents.app.dependencies import agent_repo, settings, url_check
from app.features.crawl.app.dependencies import page_repo
from app.main import app
from app.worker.app.dependencies import job_repo
from tests.features.agents.fake_agent_repo import BrokenJobRepo, FakeAgentRepo, allow_every_url
from tests.features.crawl.fakes import Events, FakePageRepo
from tests.worker.fake_job_repo import FakeJobRepo


@pytest.fixture
def agents() -> FakeAgentRepo:
    return FakeAgentRepo()


@pytest.fixture
def jobs() -> FakeJobRepo:
    return FakeJobRepo()


@pytest.fixture
async def client(agents: FakeAgentRepo, jobs: FakeJobRepo) -> AsyncIterator[httpx2.AsyncClient]:
    app.dependency_overrides[agent_repo] = lambda: agents
    app.dependency_overrides[job_repo] = lambda: jobs
    app.dependency_overrides[url_check] = lambda: allow_every_url
    app.dependency_overrides[page_repo] = lambda: FakePageRepo(Events())
    app.dependency_overrides[settings] = lambda: Settings("unused", "voyage-4/1024")
    transport = httpx2.ASGITransport(app=app)
    async with httpx2.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


@pytest.mark.anyio
async def test_create_then_read_the_agent_and_its_job(
    client: httpx2.AsyncClient, agents: FakeAgentRepo, jobs: FakeJobRepo
) -> None:
    response = await client.post("/agents", json={"site_url": "Example.com/#top"})
    assert response.status_code == 202
    body = response.json()
    assert set(body) == {"agent_id", "job_id"}

    agent = (await client.get(f"/agents/{body['agent_id']}")).json()
    assert agent["site_url"] == "https://example.com/"
    assert agent["status"] == "importing"
    assert agent["embedding_model"] == "voyage-4/1024"
    assert agent["pages"] == {"indexed": 0, "skipped": 0, "failed": 0, "chunks": 0}

    job = (await client.get(f"/jobs/{body['job_id']}")).json()
    assert job["kind"] == "crawl_site"
    assert job["status"] == "queued"
    assert job["agent_id"] == body["agent_id"]
    assert job["progress"] == {}
    assert job["error"] is None


@pytest.mark.anyio
@pytest.mark.parametrize(
    "site_url",
    ["ftp://example.com", "https://", "localhost:8000", "http://127.0.0.1/", "http://10.0.0.5/",
     "http://169.254.169.254/latest/meta-data/", "http://[::1]/"],
)  # fmt: skip
async def test_addresses_we_wont_import_get_422(
    client: httpx2.AsyncClient, agents: FakeAgentRepo, site_url: str
) -> None:
    app.dependency_overrides.pop(url_check)  # the real check; these need no internet
    response = await client.post("/agents", json={"site_url": site_url})
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], str)
    assert agents.agents == {}


@pytest.mark.anyio
async def test_an_empty_body_gets_422(client: httpx2.AsyncClient) -> None:
    assert (await client.post("/agents", json={})).status_code == 422
    assert (await client.post("/agents", json={"site_url": ""})).status_code == 422


@pytest.mark.anyio
async def test_queue_down_gives_503_and_a_failed_agent(
    client: httpx2.AsyncClient, agents: FakeAgentRepo
) -> None:
    app.dependency_overrides[job_repo] = lambda: BrokenJobRepo()
    response = await client.post("/agents", json={"site_url": "example.com"})
    assert response.status_code == 503
    assert "database is down" not in response.text  # no internals in the answer
    [agent] = agents.agents.values()
    assert agent.status == "failed"


@pytest.mark.anyio
async def test_unknown_ids_get_404(client: httpx2.AsyncClient) -> None:
    assert (await client.get(f"/agents/{uuid.uuid4()}")).status_code == 404
    assert (await client.get("/jobs/999")).status_code == 404
    assert (await client.get("/agents/not-a-uuid")).status_code == 422


@pytest.mark.anyio
async def test_a_job_shows_its_progress_and_error(
    client: httpx2.AsyncClient, jobs: FakeJobRepo
) -> None:
    job_id = await jobs.add("crawl_site", uuid.uuid4(), {})
    jobs.jobs[job_id].progress = {"stage": "fetching", "pages_done": 37}
    jobs.jobs[job_id].error = "timeout"
    job = (await client.get(f"/jobs/{job_id}")).json()
    assert job["progress"] == {"stage": "fetching", "pages_done": 37}
    assert job["error"] == "timeout"
