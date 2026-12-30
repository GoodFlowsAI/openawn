"""The chat routes with fake ports: status codes, the event stream and CORS."""

import json
import uuid
from collections.abc import AsyncIterator

import httpx2
import pytest

from app.features.chat.app.dependencies import chat_agents, chat_repo, make_answer_model, search
from app.features.chat.domain.limits import RecentCounts
from app.main import app
from app.rag.answer.fake import FakeModel
from tests.features.chat.fakes import AGENT, FakeChatAgents, FakeChatRepo, FakeSearch, fees_page

pytestmark = pytest.mark.anyio
BODY = {"question": "What are the fees?", "visitor_id": "visitor-123"}


@pytest.fixture
def repo() -> FakeChatRepo:
    return FakeChatRepo()


@pytest.fixture
async def client(repo: FakeChatRepo) -> AsyncIterator[httpx2.AsyncClient]:
    model = FakeModel("Fees are 500 a term [1].")
    app.dependency_overrides[chat_agents] = lambda: FakeChatAgents()
    app.dependency_overrides[chat_repo] = lambda: repo
    app.dependency_overrides[search] = lambda: FakeSearch([fees_page()])
    app.dependency_overrides[make_answer_model] = lambda: lambda: model
    transport = httpx2.ASGITransport(app=app)
    async with httpx2.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


def parse(body: str) -> list[tuple[str, dict]]:
    events = []
    for block in body.strip().split("\n\n"):
        name, data = block.split("\n")
        events.append((name.removeprefix("event: "), json.loads(data.removeprefix("data: "))))
    return events


async def test_the_answer_streams_as_server_sent_events(client: httpx2.AsyncClient) -> None:
    response = await client.post(f"/agents/{AGENT.id}/chat", json=BODY)

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = parse(response.text)
    names = [name for name, _ in events]
    assert names[0] == "start" and names[-1] == "done"
    assert uuid.UUID(events[0][1]["conversation_id"])
    assert "".join(d["text"] for n, d in events if n == "token") == "Fees are 500 a term [1]."
    assert (
        "sources",
        {"sources": [{"url": "https://www.greenvalley.edu/fees", "title": "Fees"}]},
    ) in events


async def test_unknown_agent_is_404(client: httpx2.AsyncClient) -> None:
    response = await client.post(f"/agents/{uuid.uuid4()}/chat", json=BODY)

    assert response.status_code == 404


async def test_rate_limited_is_429(client: httpx2.AsyncClient, repo: FakeChatRepo) -> None:
    repo.counts = RecentCounts(30, 0, 0)

    response = await client.post(f"/agents/{AGENT.id}/chat", json=BODY)

    assert response.status_code == 429
    assert "try again" in response.json()["detail"]


@pytest.mark.parametrize(
    "body",
    [
        {**BODY, "question": "   "},
        {**BODY, "visitor_id": "short"},
        {**BODY, "visitor_id": "has spaces in it"},
        {"question": "Fees?"},
    ],
)
async def test_bad_requests_are_422(client: httpx2.AsyncClient, body: dict) -> None:
    assert (await client.post(f"/agents/{AGENT.id}/chat", json=body)).status_code == 422


async def test_missing_model_key_is_503(client: httpx2.AsyncClient, monkeypatch) -> None:
    del app.dependency_overrides[make_answer_model]
    monkeypatch.setenv("LLM_MODEL", "claude-haiku-5-5")
    monkeypatch.setenv("LLM_API_KEY", "")

    response = await client.post(f"/agents/{AGENT.id}/chat", json=BODY)

    assert response.status_code == 503
    assert "LLM_API_KEY" in response.json()["detail"]


async def test_widget_settings(client: httpx2.AsyncClient) -> None:
    response = await client.get(f"/agents/{AGENT.id}/widget")

    assert response.json() == {
        "name": "Green Valley School",
        "site_host": "greenvalley.edu",
        "greeting": "Hi! Ask me anything about Green Valley School.",
        "color": "#C8F051",
        "position": "right",
        "starter_questions": [],
    }


async def test_the_widget_reports_the_page_it_loaded_on(client: httpx2.AsyncClient) -> None:
    agents = FakeChatAgents()
    app.dependency_overrides[chat_agents] = lambda: agents
    headers = {"origin": "https://www.greenvalley.edu"}
    await client.get(f"/agents/{AGENT.id}/widget", headers=headers)
    await client.get(f"/agents/{AGENT.id}/widget")  # no page named: nothing to note

    assert agents.seen == [(AGENT.id, "www.greenvalley.edu")]


async def test_any_website_may_call_the_chat(client: httpx2.AsyncClient) -> None:
    response = await client.options(
        f"/agents/{AGENT.id}/chat",
        headers={"Origin": "https://www.greenvalley.edu", "Access-Control-Request-Method": "POST",
                 "Access-Control-Request-Headers": "content-type"},
    )  # fmt: skip

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "*"
    assert "access-control-allow-credentials" not in response.headers
