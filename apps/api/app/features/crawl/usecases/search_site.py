"""Find the chunks that may answer a visitor's question: hybrid search.

Vector search finds chunks that mean the same thing in other words (and other
languages); full-text search finds exact names, numbers and codes ("AEEE", "+971").
The two ranked lists are merged with reciprocal rank fusion.
"""

import asyncio
import uuid

from app.features.crawl.domain.agent_site import UnknownAgentError
from app.features.crawl.usecases.ports import Agents, ChunkSearch, MakeEmbedder
from app.rag.embeddings.by_name import has_meaning
from app.rag.retrieval.fusion import fuse
from app.rag.retrieval.passage import Passage

# Chunks kept for the next step (re-rank or answer).
LIMIT = 20


async def search_site(
    agent_id: uuid.UUID,
    question: str,
    agents: Agents,
    chunks: ChunkSearch,
    make_embedder: MakeEmbedder,
    limit: int = LIMIT,
) -> list[Passage]:
    site = await agents.site_of(agent_id)
    if site is None:
        raise UnknownAgentError(agent_id)
    if not has_meaning(site.embedding_model):
        # fake/1024 vectors are noise: full-text search alone gives better results.
        return fuse(await chunks.by_text(agent_id, question, limit), limit=limit)

    embedder = make_embedder(site.embedding_model)
    vector, by_text = await asyncio.gather(
        embedder.embed_query(question), chunks.by_text(agent_id, question, limit)
    )
    by_vector = await chunks.by_vector(agent_id, vector, limit)
    return fuse(by_vector, by_text, limit=limit)
