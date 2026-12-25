"""The embedder for a model name such as "voyage-4/1024" (what agents.embedding_model holds).

"fake/1024" gives FakeEmbedder: no key, no cost, vectors that mean nothing. It lets an
import run end to end in local development and in the docker compose check; answers
then rely on full-text search alone. Never use it for a real site.
"""

from app.rag.embeddings.embedder import DIMENSIONS, Embedder, EmbeddingError
from app.rag.embeddings.fake import FakeEmbedder
from app.rag.embeddings.voyage import VoyageEmbedder


def embedder_for(model_name: str, api_key: str) -> Embedder:
    model, _, size = model_name.partition("/")
    if size != str(DIMENSIONS):
        raise EmbeddingError(f"{model_name}: vectors must have {DIMENSIONS} numbers")
    if model == "fake":
        return FakeEmbedder()
    if model.startswith("voyage-"):
        return VoyageEmbedder(api_key, model=model)
    raise EmbeddingError(f"Unknown embedding model {model_name!r}")


def has_meaning(model_name: str) -> bool:
    """False for fake/1024, whose vectors say nothing about the text."""
    return not model_name.startswith("fake/")
