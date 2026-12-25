import pytest

from app.rag.embeddings.by_name import embedder_for
from app.rag.embeddings.embedder import EmbeddingError
from app.rag.embeddings.fake import FakeEmbedder
from app.rag.embeddings.voyage import VoyageEmbedder


def test_voyage_models() -> None:
    embedder = embedder_for("voyage-4/1024", "test-key")
    assert isinstance(embedder, VoyageEmbedder)
    assert embedder.model == "voyage-4"
    assert embedder.model_name == "voyage-4/1024"


def test_fake_needs_no_key() -> None:
    assert isinstance(embedder_for("fake/1024", ""), FakeEmbedder)


@pytest.mark.parametrize(
    ("name", "message"),
    [
        ("voyage-4/512", "1024"),
        ("voyage-4", "1024"),
        ("text-embedding-3-small/1024", "Unknown"),
        ("voyage-4/1024", "EMBEDDING_API_KEY"),  # no key
    ],
)
def test_refused(name: str, message: str) -> None:
    with pytest.raises(EmbeddingError, match=message):
        embedder_for(name, "")
