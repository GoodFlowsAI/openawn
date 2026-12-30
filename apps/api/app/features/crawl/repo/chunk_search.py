"""Vector and full-text search over one agent's chunks (implements ChunkSearch).

Both searches filter by agent_id first: one agent never sees another's chunks.
"""

import uuid

from sqlalchemy import Row, bindparam, func, literal_column, select, text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.types import Text

from app.features.crawl.repo.tables import ChunkRow
from app.rag.retrieval.passage import Passage
from app.rag.retrieval.text_query import or_query, question_words, rare_words

_COLUMNS = (ChunkRow.id, ChunkRow.url, ChunkRow.title, ChunkRow.heading, ChunkRow.content)

# The HNSW index holds every agent's chunks. Without iterative scans (pgvector 0.8+),
# filtering by agent after the index scan can return fewer chunks than asked for.
_ITERATIVE_SCAN = text("SET LOCAL hnsw.iterative_scan = strict_order")

# For each question word: how many of the agent's chunks contain it.
_CHUNKS_WITH_WORD = text("""
    SELECT word, (
        SELECT count(*) FROM chunks
        WHERE agent_id = :agent_id AND search_text @@ plainto_tsquery('simple', word)
    )
    FROM unnest(:words) AS word
""").bindparams(bindparam("words", type_=ARRAY(Text)))

# Not mapped on ChunkRow (Python never reads or writes it).
_SEARCH_TEXT = literal_column("chunks.search_text")


class SqlChunkSearch:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self.sessions = sessions

    async def by_vector(
        self, agent_id: uuid.UUID, vector: list[float], limit: int
    ) -> list[Passage]:
        statement = (
            select(*_COLUMNS)
            .where(ChunkRow.agent_id == agent_id)
            .order_by(ChunkRow.embedding.cosine_distance(vector))
            .limit(limit)
        )
        async with self.sessions.begin() as session:
            await session.execute(_ITERATIVE_SCAN)
            return [_passage(row) for row in await session.execute(statement)]

    async def by_text(self, agent_id: uuid.UUID, question: str, limit: int) -> list[Passage]:
        words = question_words(question)
        if not words:
            return []
        async with self.sessions() as session:
            total = await session.scalar(
                select(func.count()).select_from(ChunkRow).where(ChunkRow.agent_id == agent_id)
            )
            params = {"agent_id": agent_id, "words": words}
            counts = await session.execute(_CHUNKS_WITH_WORD, params)
            words = rare_words(words, dict(counts.all()), total or 0)
            query = func.websearch_to_tsquery("simple", or_query(words))
            statement = (
                select(*_COLUMNS)
                .where(ChunkRow.agent_id == agent_id, _SEARCH_TEXT.op("@@")(query))
                .order_by(func.ts_rank(_SEARCH_TEXT, query).desc(), ChunkRow.id)
                .limit(limit)
            )
            return [_passage(row) for row in await session.execute(statement)]


def _passage(row: Row) -> Passage:
    chunk_id, url, title, heading, content = row
    return Passage(chunk_id, url, title, heading, content)
