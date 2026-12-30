"""search_site with fakes: which searches run, and how their results are merged."""

import uuid

import pytest

from app.features.crawl.domain.agent_site import AgentSite, UnknownAgentError
from app.features.crawl.usecases.search_site import search_site
from app.rag.embeddings.fake import FakeEmbedder
from app.rag.retrieval.passage import Passage
from tests.features.crawl.fakes import Events, FakeAgents

pytestmark = pytest.mark.anyio

AGENT = uuid.uuid4()


def passage(chunk_id: int) -> Passage:
    return Passage(chunk_id, f"https://example.com/{chunk_id}", "Title", None, "text")


class FakeChunkSearch:
    def __init__(self, by_vector: list[Passage], by_text: list[Passage]) -> None:
        self.vector_results, self.text_results = by_vector, by_text
        self.calls: list[str] = []

    async def by_vector(self, agent_id, vector, limit):
        self.calls.append("vector")
        return self.vector_results[:limit]

    async def by_text(self, agent_id, question, limit):
        self.calls.append("text")
        return self.text_results[:limit]


def agents_with(model: str) -> FakeAgents:
    agents = FakeAgents(Events())
    agents.sites[AGENT] = AgentSite(AGENT, "https://example.com", 200, model)
    return agents


async def test_merges_vector_and_text_results() -> None:
    chunks = FakeChunkSearch(by_vector=[passage(1), passage(2)], by_text=[passage(2)])
    models: list[str] = []

    def make_embedder(model: str) -> FakeEmbedder:
        models.append(model)
        return FakeEmbedder()

    found = await search_site(AGENT, "fees?", agents_with("voyage-4/1024"), chunks, make_embedder)

    assert [p.chunk_id for p in found] == [2, 1]
    assert sorted(chunks.calls) == ["text", "vector"]
    assert models == ["voyage-4/1024"]  # the agent's own model embeds the question


async def test_fake_vectors_are_not_searched() -> None:
    chunks = FakeChunkSearch(by_vector=[passage(1)], by_text=[passage(2)])

    def no_embedder(model: str) -> FakeEmbedder:
        raise AssertionError("fake/1024 needs no embedder")

    found = await search_site(AGENT, "fees?", agents_with("fake/1024"), chunks, no_embedder)

    assert [p.chunk_id for p in found] == [2]
    assert chunks.calls == ["text"]


async def test_keeps_the_limit() -> None:
    chunks = FakeChunkSearch(by_vector=[passage(n) for n in range(30)], by_text=[])

    found = await search_site(
        AGENT, "fees?", agents_with("voyage-4/1024"), chunks, lambda _: FakeEmbedder(), limit=5
    )

    assert len(found) == 5


async def test_unknown_agent() -> None:
    with pytest.raises(UnknownAgentError):
        await search_site(
            uuid.uuid4(), "fees?", agents_with("fake/1024"), FakeChunkSearch([], []), FakeEmbedder
        )
