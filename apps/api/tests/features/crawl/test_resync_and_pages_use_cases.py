import uuid

import pytest

from app.features.crawl.domain.agent_site import AgentSite, UnknownAgentError
from app.features.crawl.domain.page import PageToSave
from app.features.crawl.usecases.count_pages import count_pages
from app.features.crawl.usecases.list_pages import list_pages
from app.features.crawl.usecases.resync_site import resync_site
from tests.features.crawl.fakes import Events, FakeAgents, FakePageRepo
from tests.worker.fake_job_repo import FakeJobRepo


def agents_with_one() -> tuple[FakeAgents, uuid.UUID]:
    agents = FakeAgents(Events())
    agent_id = uuid.uuid4()
    agents.sites[agent_id] = AgentSite(agent_id, "https://example.com/", 200, "fake/1024")
    return agents, agent_id


@pytest.mark.anyio
async def test_a_second_click_returns_the_same_job() -> None:
    agents, agent_id = agents_with_one()
    jobs = FakeJobRepo()
    first = await resync_site(agents, jobs, agent_id)
    assert await resync_site(agents, jobs, agent_id) == first
    assert jobs.jobs[first].job.kind == "crawl_site"


@pytest.mark.anyio
async def test_unknown_agents_are_refused() -> None:
    agents = FakeAgents(Events())
    with pytest.raises(UnknownAgentError):
        await resync_site(agents, FakeJobRepo(), uuid.uuid4())
    with pytest.raises(UnknownAgentError):
        await list_pages(agents, FakePageRepo(Events()), uuid.uuid4())


@pytest.mark.anyio
async def test_list_and_count_pages() -> None:
    agents, agent_id = agents_with_one()
    pages = FakePageRepo(Events())
    await pages.save_page(agent_id, PageToSave("https://example.com/", "indexed", title="Home"))
    await pages.save_page(agent_id, PageToSave("https://example.com/x", "failed", "http 404"))
    listed = await list_pages(agents, pages, agent_id)
    assert [(page.url, page.status, page.reason) for page in listed] == [
        ("https://example.com/", "indexed", None),
        ("https://example.com/x", "failed", "http 404"),
    ]
    counts = await count_pages(pages, agent_id)
    assert (counts.indexed, counts.skipped, counts.failed) == (1, 0, 1)
