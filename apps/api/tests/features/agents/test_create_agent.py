import uuid

import pytest

from app.features.agents.domain.agent import AgentNotFoundError
from app.features.agents.domain.site_url import InvalidSiteUrl
from app.features.agents.usecases.create_agent import (
    CRAWL_SITE_JOB,
    ImportNotQueuedError,
    create_agent,
)
from app.features.agents.usecases.get_agent import get_agent
from tests.features.agents.fake_agent_repo import BrokenJobRepo, FakeAgentRepo, allow_every_url
from tests.worker.fake_job_repo import FakeJobRepo


@pytest.mark.anyio
async def test_creates_an_importing_agent_and_queues_the_crawl() -> None:
    agents, jobs = FakeAgentRepo(), FakeJobRepo()
    created = await create_agent(agents, jobs, allow_every_url, "Example.com", "voyage-4/1024")
    assert created.agent.site_url == "https://example.com/"
    assert created.agent.status == "importing"
    assert created.agent.embedding_model == "voyage-4/1024"
    job = jobs.jobs[created.job_id].job
    assert (job.kind, job.agent_id) == (CRAWL_SITE_JOB, created.agent.id)


@pytest.mark.anyio
async def test_a_refused_url_saves_nothing() -> None:
    async def refuse(url: str) -> None:
        raise InvalidSiteUrl("example.com points to a private network address")

    agents, jobs = FakeAgentRepo(), FakeJobRepo()
    with pytest.raises(InvalidSiteUrl):
        await create_agent(agents, jobs, refuse, "example.com", "voyage-4/1024")
    assert agents.agents == {}
    assert jobs.jobs == {}


@pytest.mark.anyio
async def test_the_url_check_sees_the_normalised_url() -> None:
    seen: list[str] = []

    async def remember(url: str) -> None:
        seen.append(url)

    await create_agent(FakeAgentRepo(), FakeJobRepo(), remember, "Example.com#x", "m/1024")
    assert seen == ["https://example.com/"]


@pytest.mark.anyio
async def test_when_the_queue_fails_the_agent_is_marked_failed() -> None:
    agents = FakeAgentRepo()
    with pytest.raises(ImportNotQueuedError):
        await create_agent(agents, BrokenJobRepo(), allow_every_url, "example.com", "m/1024")
    [agent] = agents.agents.values()
    assert agent.status == "failed"


@pytest.mark.anyio
async def test_get_agent() -> None:
    agents = FakeAgentRepo()
    created = await create_agent(agents, FakeJobRepo(), allow_every_url, "example.com", "m/1024")
    assert await get_agent(agents, created.agent.id) == created.agent
    with pytest.raises(AgentNotFoundError):
        await get_agent(agents, uuid.uuid4())
