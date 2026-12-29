"""An embedder for tests: fixed vectors, no network, no cost.

The same text always gives the same vector, and it remembers every call, so a test
can check that an unchanged page made no embedding call.
"""

import hashlib
import math

from app.rag.embeddings.embedder import DIMENSIONS


class FakeEmbedder:
    model_name = f"fake/{DIMENSIONS}"

    def __init__(self) -> None:
        self.document_calls: list[list[str]] = []
        self.query_calls: list[str] = []

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        self.document_calls.append(list(texts))
        return [vector_for(text) for text in texts]

    async def embed_query(self, text: str) -> list[float]:
        self.query_calls.append(text)
        return vector_for(text)

    @property
    def texts_embedded(self) -> int:
        return sum(len(call) for call in self.document_calls)


def vector_for(text: str) -> list[float]:
    """A unit-length vector made from the text's SHA-256: different texts, different vectors."""
    numbers: list[float] = []
    counter = 0
    while len(numbers) < DIMENSIONS:
        digest = hashlib.sha256(f"{counter}:{text}".encode()).digest()
        numbers.extend((byte - 127.5) / 127.5 for byte in digest)
        counter += 1
    numbers = numbers[:DIMENSIONS]
    length = math.sqrt(sum(n * n for n in numbers))
    return [n / length for n in numbers]
