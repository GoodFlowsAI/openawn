"""The embedder for an agent's model, with the API key from the settings.

Tests pass a fake instead (the use cases take a MakeEmbedder).
"""

from app.core.config import get_settings
from app.rag.embeddings.by_name import embedder_for
from app.rag.embeddings.embedder import Embedder


def embedder_from_settings(model_name: str) -> Embedder:
    return embedder_for(model_name, get_settings().embedding_api_key)
