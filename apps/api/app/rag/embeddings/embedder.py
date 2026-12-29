"""The interface every embedder follows."""

from typing import Protocol

# Every vector we store has this many numbers (chunks.embedding is halfvec(1024)).
# The same number is in features/crawl/repo/tables.py, which rag/ may not import.
DIMENSIONS = 1024


class EmbeddingError(Exception):
    """The provider refused or failed. The message never contains the API key."""


class Embedder(Protocol):
    # Recorded on the agent, for example "voyage-4/1024": vectors from two models
    # can't be compared.
    model_name: str

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """One vector per text, in the same order. For chunks of a page."""

    async def embed_query(self, text: str) -> list[float]:
        """One vector for a visitor's question."""
