import pytest

from app.features.agents.usecases.finish_import import finish_import
from app.features.agents.usecases.give_up_import import give_up_import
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


@pytest.mark.anyio
async def test_giving_up_fails_a_first_import_but_keeps_a_ready_agent_ready() -> None:
    agents = FakeAgentRepo()
    first = await agents.add("https://new.example/", "m/1024")
    ready = await agents.add("https://example.com/", "m/1024")
    await finish_import(agents, ready.id, pages_indexed=5)
    await give_up_import(agents, first.id)
    await give_up_import(agents, ready.id)
    assert agents.agents[first.id].status == "failed"
    assert agents.agents[ready.id].status == "ready"
