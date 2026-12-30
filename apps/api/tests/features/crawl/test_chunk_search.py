"""SqlChunkSearch on the local test Postgres."""

from collections.abc import AsyncIterator

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session

from app.features.crawl.repo.chunk_search import SqlChunkSearch
from tests.database.factories import make_agent, make_chunk, make_page, unit_vector
from tests.database.setup_db import TEST_DATABASE_URL

pytestmark = pytest.mark.anyio


@pytest.fixture
async def search(db: Session) -> AsyncIterator[SqlChunkSearch]:
    engine = create_async_engine(TEST_DATABASE_URL)
    yield SqlChunkSearch(async_sessionmaker(engine, expire_on_commit=False))
    await engine.dispose()


def contents(passages) -> list[str]:
    return [p.content for p in passages]


async def test_vector_search_closest_first(db: Session, search: SqlChunkSearch) -> None:
    agent = make_agent(db)
    page = make_page(db, agent, url="https://example.com/fees")
    make_chunk(db, page, content="about fees", embedding=unit_vector(0))
    make_chunk(db, page, content="about buses", embedding=unit_vector(1))
    db.commit()

    found = await search.by_vector(agent.id, unit_vector(1), limit=5)

    assert contents(found) == ["about buses", "about fees"]
    assert found[0].url == "https://example.com/fees"
    assert found[0].title == "Example page"


@pytest.mark.parametrize(
    ("question", "content"),
    [
        ("What are the admission fees?", "Admission fees for the 2027 school year"),
        ("പ്രവേശന ഫീസ് എത്ര?", "പ്രവേശന ഫീസ് വിവരങ്ങൾ"),
        ("प्रवेश फीस कितनी है?", "प्रवेश फीस की जानकारी"),
        ("சேர்க்கை கட்டணம் என்ன?", "சேர்க்கை கட்டணம் விவரங்கள்"),
        ("ما هي رسوم التسجيل؟", "رسوم التسجيل للطلاب الجدد"),
    ],
)
async def test_text_search_in_every_language(
    db: Session, search: SqlChunkSearch, question: str, content: str
) -> None:
    agent = make_agent(db)
    page = make_page(db, agent)
    make_chunk(db, page, content="Bus routes and timings")
    make_chunk(db, page, content=content)
    db.commit()

    assert contents(await search.by_text(agent.id, question, limit=5)) == [content]


async def test_common_words_do_not_outrank_the_rare_one(
    db: Session, search: SqlChunkSearch
) -> None:
    agent = make_agent(db)
    page = make_page(db, agent)
    for n in range(24):
        make_chunk(
            db, page, content=f"What is the plan for the term {n}? It is the best of the year."
        )
    make_chunk(db, page, content="Coimbatore campus phone: 0422 2685 000")
    db.commit()

    found = await search.by_text(agent.id, "What is the phone of the Coimbatore campus?", limit=3)

    assert contents(found) == ["Coimbatore campus phone: 0422 2685 000"]


async def test_a_question_without_words_finds_nothing(db: Session, search: SqlChunkSearch) -> None:
    agent = make_agent(db)
    make_chunk(db, make_page(db, agent))
    db.commit()

    assert await search.by_text(agent.id, "?!", limit=5) == []


async def test_never_returns_another_agents_chunks(db: Session, search: SqlChunkSearch) -> None:
    mine, other = make_agent(db), make_agent(db)
    make_chunk(db, make_page(db, mine), content="my fees page", embedding=unit_vector(1))
    make_chunk(db, make_page(db, other), content="other fees page", embedding=unit_vector(0))
    db.commit()

    assert contents(await search.by_vector(mine.id, unit_vector(0), limit=5)) == ["my fees page"]
    assert contents(await search.by_text(mine.id, "fees", limit=5)) == ["my fees page"]


async def test_vector_search_fills_the_limit_when_other_agents_have_closer_chunks(
    db: Session, search: SqlChunkSearch
) -> None:
    """HNSW returns the nearest chunks of all agents; the iterative scan keeps going
    until this agent has enough."""
    mine, other = make_agent(db), make_agent(db)
    for n in range(3):
        make_chunk(
            db, make_page(db, mine, url=f"https://example.com/{n}"), embedding=unit_vector(n + 10)
        )
    other_page = make_page(db, other)
    for _ in range(60):
        make_chunk(db, other_page, embedding=unit_vector(0))
    db.commit()

    assert len(await search.by_vector(mine.id, unit_vector(0), limit=3)) == 3
