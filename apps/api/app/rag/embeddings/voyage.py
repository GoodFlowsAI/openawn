"""Embeddings from Voyage AI (voyage-4 at 1024 dimensions by default).

input_type "document" for chunks and "query" for questions: Voyage adds a fixed
instruction for each, and both land in the same vector space.
API: POST https://api.voyageai.com/v1/embeddings
"""

import asyncio

import httpx2

from app.rag.embeddings.batching import make_batches
from app.rag.embeddings.embedder import DIMENSIONS, EmbeddingError
from app.rag.embeddings.retry import Sleep, send_with_retries

API_URL = "https://api.voyageai.com/v1/embeddings"
DEFAULT_MODEL = "voyage-4"
TIMEOUT_SECONDS = 60.0


class VoyageEmbedder:
    def __init__(
        self,
        api_key: str,
        model: str = DEFAULT_MODEL,
        client: httpx2.AsyncClient | None = None,
        sleep: Sleep = asyncio.sleep,
    ) -> None:
        if not api_key:
            raise EmbeddingError("No embedding API key: set EMBEDDING_API_KEY")
        self.api_key = api_key
        self.model = model
        self.model_name = f"{model}/{DIMENSIONS}"
        self.client = client or httpx2.AsyncClient(timeout=TIMEOUT_SECONDS)
        self.sleep = sleep  # tests pass a sleep that doesn't wait

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for batch in make_batches(texts):
            vectors.extend(await self.embed(batch, "document"))
        return vectors

    async def embed_query(self, text: str) -> list[float]:
        return (await self.embed([text], "query"))[0]

    async def embed(self, texts: list[str], input_type: str) -> list[list[float]]:
        if not texts:
            return []
        body = {
            "input": texts,
            "model": self.model,
            "input_type": input_type,
            "output_dimension": DIMENSIONS,
            # Never cut a text silently: our chunks are about 500 tokens, so a text over
            # the model's limit is a bug we want to see.
            "truncation": False,
        }
        headers = {"Authorization": f"Bearer {self.api_key}"}
        response = await send_with_retries(
            lambda: self.client.post(API_URL, json=body, headers=headers), self.sleep
        )
        if response.status_code != 200:
            raise EmbeddingError(f"Voyage answered {response.status_code}: {error_text(response)}")
        return read_vectors(response.json(), len(texts))


def read_vectors(payload: dict, expected: int) -> list[list[float]]:
    """Voyage's {"data": [{"index": 0, "embedding": [...]}, ...]} -> vectors in input order."""
    rows = sorted(payload.get("data", []), key=lambda row: row["index"])
    if len(rows) != expected:
        raise EmbeddingError(f"Asked for {expected} vectors, got {len(rows)}")
    vectors = [row["embedding"] for row in rows]
    for vector in vectors:
        if len(vector) != DIMENSIONS:
            raise EmbeddingError(f"Expected {DIMENSIONS} numbers per vector, got {len(vector)}")
    return vectors


def error_text(response: httpx2.Response) -> str:
    """Voyage's error message, if it sent one, cut short."""
    try:
        detail = response.json().get("detail")
    except ValueError:
        detail = None
    return str(detail or response.text)[:300]
