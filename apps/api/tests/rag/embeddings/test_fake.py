import math

import pytest

from app.rag.embeddings.embedder import DIMENSIONS
from app.rag.embeddings.fake import FakeEmbedder


@pytest.mark.anyio
async def test_same_text_same_vector_and_different_text_different_vector() -> None:
    embedder = FakeEmbedder()
    first, again, other = await embedder.embed_documents(["fees", "fees", "bus"])
    assert first == again
    assert first != other
    assert len(first) == DIMENSIONS
    assert math.isclose(sum(n * n for n in first), 1.0)


@pytest.mark.anyio
async def test_it_remembers_every_call() -> None:
    embedder = FakeEmbedder()
    await embedder.embed_documents(["a", "b"])
    await embedder.embed_documents(["c"])
    await embedder.embed_query("what are the fees?")
    assert embedder.texts_embedded == 3
    assert embedder.query_calls == ["what are the fees?"]
    assert embedder.model_name == "fake/1024"
