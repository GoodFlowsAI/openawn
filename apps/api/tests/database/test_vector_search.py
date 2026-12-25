from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.features.crawl.repo.tables import ChunkRow
from tests.database.factories import make_agent, make_chunk, make_page, unit_vector


def nearest_chunks(db: Session, agent_id, query: list[float]) -> list[str]:
    """The agent's chunks, closest to the query vector first (cosine distance)."""
    rows = db.scalars(
        select(ChunkRow.content)
        .where(ChunkRow.agent_id == agent_id)
        .order_by(ChunkRow.embedding.cosine_distance(query))
        .limit(5)
    )
    return list(rows)


def test_closest_chunk_comes_first(db: Session) -> None:
    agent = make_agent(db)
    page = make_page(db, agent)
    make_chunk(db, page, content="about fees", embedding=unit_vector(0))
    make_chunk(db, page, content="about buses", embedding=unit_vector(1))

    assert nearest_chunks(db, agent.id, unit_vector(1)) == ["about buses", "about fees"]


def test_search_returns_only_the_agents_own_chunks(db: Session) -> None:
    mine = make_agent(db)
    other = make_agent(db)
    make_chunk(db, make_page(db, mine), content="my chunk", embedding=unit_vector(1))
    # The other agent's chunk is a perfect match, but must never be returned.
    make_chunk(db, make_page(db, other), content="other chunk", embedding=unit_vector(0))

    assert nearest_chunks(db, mine.id, unit_vector(0)) == ["my chunk"]


def test_embedding_is_stored_and_read_back(db: Session) -> None:
    page = make_page(db, make_agent(db))
    chunk = make_chunk(db, page, embedding=unit_vector(7))
    db.expire(chunk)

    assert list(chunk.embedding) == unit_vector(7)


def test_cosine_search_can_use_the_hnsw_index(db: Session) -> None:
    """The index is built for cosine distance (<=>); a query must be able to use it."""
    db.execute(text("SET LOCAL enable_seqscan = off"))
    plan = db.execute(
        text("""
            EXPLAIN SELECT id FROM chunks
            ORDER BY embedding <=> CAST(:query AS halfvec)
            LIMIT 5
        """),
        {"query": str(unit_vector(0))},
    )

    assert "chunks_embedding_idx" in "\n".join(plan.scalars())
