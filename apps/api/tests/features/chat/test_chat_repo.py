"""SqlChatRepo on the local test Postgres."""

import uuid
from collections.abc import AsyncIterator

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session

from app.features.chat.repo.chat_repo import SqlChatRepo
from app.rag.answer.answer import Turn
from app.rag.answer.events import Source
from tests.database.factories import make_agent
from tests.database.setup_db import TEST_DATABASE_URL

pytestmark = pytest.mark.anyio


@pytest.fixture
async def repo(db: Session) -> AsyncIterator[SqlChatRepo]:
    engine = create_async_engine(TEST_DATABASE_URL)
    yield SqlChatRepo(async_sessionmaker(engine, expire_on_commit=False))
    await engine.dispose()


async def test_a_conversation_keeps_its_messages_in_order(db: Session, repo: SqlChatRepo) -> None:
    agent = make_agent(db)
    db.commit()
    conversation = await repo.conversation(agent.id, None, "visitor-1", "ip-1")
    source = Source("https://example.com/fees", "Fees")

    await repo.add_message(conversation, "user", "Fees?")
    await repo.add_message(conversation, "assistant", "500 [1].", (source,))
    await repo.add_message(conversation, "user", "Parking?")
    await repo.add_message(conversation, "assistant", "", not_sure=True)

    assert await repo.history(conversation) == [
        Turn("user", "Fees?"), Turn("assistant", "500 [1]."),
        Turn("user", "Parking?"), Turn("assistant", ""),
    ]  # fmt: skip
    rows = db.execute(text("SELECT sources, not_sure, agent_id FROM messages ORDER BY id")).all()
    assert rows[1].sources == [{"url": "https://example.com/fees", "title": "Fees"}]
    assert rows[3].not_sure is True
    assert rows[0].agent_id == agent.id


async def test_a_conversation_is_only_continued_by_its_own_visitor_and_agent(
    db: Session, repo: SqlChatRepo
) -> None:
    agent, other_agent = make_agent(db), make_agent(db)
    db.commit()
    mine = await repo.conversation(agent.id, None, "visitor-1", "ip")

    assert await repo.conversation(agent.id, mine, "visitor-1", "ip") == mine
    assert await repo.conversation(agent.id, mine, "visitor-2", "ip") != mine
    assert await repo.conversation(other_agent.id, mine, "visitor-1", "ip") != mine
    assert await repo.conversation(agent.id, uuid.uuid4(), "visitor-1", "ip") != mine


async def test_recent_counts_only_count_questions_from_the_last_hour(
    db: Session, repo: SqlChatRepo
) -> None:
    agent = make_agent(db)
    db.commit()
    mine = await repo.conversation(agent.id, None, "visitor-1", "ip-1")
    same_ip = await repo.conversation(agent.id, None, "visitor-2", "ip-1")
    for conversation in (mine, mine, same_ip):
        await repo.add_message(conversation, "user", "Question?")
        await repo.add_message(conversation, "assistant", "Answer.")
    old = await repo.conversation(agent.id, None, "visitor-1", "ip-1")
    await repo.add_message(old, "user", "An old question?")
    db.execute(
        text("UPDATE messages SET created_at = now() - interval '61 minutes' WHERE content = :c"),
        {"c": "An old question?"},
    )
    db.commit()

    counts = await repo.recent_counts(agent.id, "visitor-1", "ip-1")

    assert (counts.visitor, counts.ip, counts.agent) == (2, 3, 3)
