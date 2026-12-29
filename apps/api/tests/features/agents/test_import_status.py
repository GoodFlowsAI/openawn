import pytest

from app.features.agents.usecases.finish_import import finish_import
from app.features.agents.usecases.name_agent import name_agent
from tests.features.agents.fake_agent_repo import FakeAgentRepo


@pytest.mark.anyio
async def test_name_agent_tidies_the_name_and_keeps_an_existing_one() -> None:
    agents = FakeAgentRepo()
    agent = await agents.add("https://example.com/", "m/1024")
    await name_agent(agents, agent.id, "  Green   Valley\nSchool ")
    assert agents.agents[agent.id].name == "Green Valley School"
    await name_agent(agents, agent.id, "Another name")
    assert agents.agents[agent.id].name == "Green Valley School"


@pytest.mark.anyio
async def test_a_blank_name_is_ignored_and_a_long_one_cut() -> None:
    agents = FakeAgentRepo()
    agent = await agents.add("https://example.com/", "m/1024")
    await name_agent(agents, agent.id, "   ")
    assert agents.agents[agent.id].name is None
    await name_agent(agents, agent.id, "x" * 200)
    assert agents.agents[agent.id].name == "x" * 80


@pytest.mark.anyio
async def test_finish_import_ready_or_failed() -> None:
    agents = FakeAgentRepo()
    good = await agents.add("https://example.com/", "m/1024")
    empty = await agents.add("https://empty.example/", "m/1024")
    assert await finish_import(agents, good.id, pages_indexed=12) == "ready"
    assert await finish_import(agents, empty.id, pages_indexed=0) == "failed"
    assert agents.agents[good.id].last_synced_at is not None
    assert agents.agents[empty.id].last_synced_at is None
