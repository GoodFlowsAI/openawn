"""Ask a question about real chunks on the local test Postgres, end to end:
agent -> hybrid search -> answer (fake model) -> saved messages."""

import json
from collections.abc import AsyncIterator

import httpx2
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session

from app.features.agents.repo.agent_repo import SqlAgentRepo
from app.features.chat.app.dependencies import chat_agents, chat_repo, make_answer_model, search
from app.features.chat.app.links import AgentsThroughUsecases, SearchThroughCrawl
from app.features.chat.repo.chat_repo import SqlChatRepo
from app.features.crawl.app.agents_link import AgentsThroughUsecases as CrawlAgents
from app.features.crawl.repo.chunk_search import SqlChunkSearch
from app.main import app
from app.rag.answer.fake import FakeModel
from app.rag.embeddings.fake import FakeEmbedder
from tests.database.factories import make_agent, make_chunk, make_page
from tests.database.setup_db import TEST_DATABASE_URL

pytestmark = pytest.mark.anyio


@pytest.fixture
async def client(db: Session) -> AsyncIterator[httpx2.AsyncClient]:
    engine = create_async_engine(TEST_DATABASE_URL)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    agents = SqlAgentRepo(sessions)
    app.dependency_overrides[chat_agents] = lambda: AgentsThroughUsecases(agents)
    app.dependency_overrides[chat_repo] = lambda: SqlChatRepo(sessions)
    app.dependency_overrides[search] = lambda: SearchThroughCrawl(
        CrawlAgents(agents), SqlChunkSearch(sessions), lambda _: FakeEmbedder()
    )
    app.dependency_overrides[make_answer_model] = lambda: FakeModel
    transport = httpx2.ASGITransport(app=app)
    async with httpx2.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()
    await engine.dispose()


async def test_answers_from_the_agents_own_pages(db: Session, client: httpx2.AsyncClient) -> None:
    agent = make_agent(db)
    db.execute(
        text("UPDATE agents SET embedding_model = 'fake/1024' WHERE id = :id"), {"id": agent.id}
    )
    page = make_page(db, agent, url="https://example.com/hours")
    make_chunk(
        db, page, content="The office is open Monday to Friday, 8 am to 5 pm. Closed on weekends."
    )
    make_chunk(
        db, make_page(db, agent, url="https://example.com/bus"), content="Buses run every hour."
    )
    db.commit()

    response = await client.post(
        f"/agents/{agent.id}/chat",
        json={"question": "When is the office open?", "visitor_id": "visitor-123"},
    )

    tokens = [json.loads(line.removeprefix("data: "))["text"]
              for block in response.text.split("\n\n") if block.startswith("event: token")
              for line in block.split("\n")[1:]]  # fmt: skip
    assert "".join(tokens).startswith("The office is open Monday to Friday")
    assert '"url": "https://example.com/hours"' in response.text
    saved = db.execute(text("SELECT role, not_sure FROM messages ORDER BY id")).all()
    assert [tuple(row) for row in saved] == [("user", False), ("assistant", False)]
