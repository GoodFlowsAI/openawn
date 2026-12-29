"""One real call to Voyage, skipped unless EMBEDDING_API_KEY is set.

Costs a fraction of a cent. Runs whenever EMBEDDING_API_KEY is in the environment:
  EMBEDDING_API_KEY=... uv run pytest tests/rag/embeddings/test_voyage_live.py
"""

import math
import os

import pytest

from app.rag.embeddings.voyage import VoyageEmbedder

KEY = os.environ.get("EMBEDDING_API_KEY", "")


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


@pytest.mark.anyio
@pytest.mark.skipif(not KEY, reason="EMBEDDING_API_KEY not set: no paid calls by default")
async def test_a_question_lands_near_its_answer_in_every_language() -> None:
    embedder = VoyageEmbedder(KEY)
    documents = await embedder.embed_documents(
        [
            "Fees are paid every quarter. A late fee of 500 rupees applies.",
            "ഫീസ് ഓരോ മൂന്നു മാസത്തിലും അടയ്ക്കണം.",
            "The school bus covers every route inside the city.",
        ]
    )
    question = await embedder.embed_query("When do I pay the fees?")
    assert all(len(vector) == 1024 for vector in [*documents, question])
    fees_en, fees_ml, bus = (cosine(question, document) for document in documents)
    assert fees_en > bus
    assert fees_ml > bus
