import json

import httpx2
import pytest

from app.rag.embeddings.embedder import DIMENSIONS, EmbeddingError
from app.rag.embeddings.voyage import API_URL, VoyageEmbedder

KEY = "test-key-not-real"


class FakeVoyage:
    """Answers like Voyage's API and records every request."""

    def __init__(self, statuses: list[int] | None = None, dimensions: int = DIMENSIONS) -> None:
        self.statuses = statuses or []
        self.dimensions = dimensions
        self.requests: list[dict] = []
        self.headers: list[httpx2.Headers] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        self.requests.append(body)
        self.headers.append(request.headers)
        if self.statuses:
            status = self.statuses.pop(0)
            if status != 200:
                return httpx2.Response(status, json={"detail": "busy"})
        # Rows come back shuffled, to prove we order them by index.
        rows = [
            {"object": "embedding", "index": i, "embedding": [float(i)] * self.dimensions}
            for i in range(len(body["input"]))
        ]
        return httpx2.Response(200, json={"data": list(reversed(rows)), "model": body["model"]})


async def no_wait(seconds: float) -> None:
    pass


def embedder_for(fake: FakeVoyage, model: str = "voyage-4") -> VoyageEmbedder:
    client = httpx2.AsyncClient(transport=httpx2.MockTransport(fake))
    return VoyageEmbedder(KEY, model=model, client=client, sleep=no_wait)


@pytest.mark.anyio
async def test_documents_are_sent_as_documents_and_come_back_in_order() -> None:
    fake = FakeVoyage()
    vectors = await embedder_for(fake).embed_documents(["fees", "bus", "admissions"])
    assert [vector[0] for vector in vectors] == [0.0, 1.0, 2.0]
    request = fake.requests[0]
    assert request["input_type"] == "document"
    assert request["model"] == "voyage-4"
    assert request["output_dimension"] == 1024
    assert request["truncation"] is False
    assert fake.headers[0]["authorization"] == f"Bearer {KEY}"


@pytest.mark.anyio
async def test_a_question_is_sent_as_a_query() -> None:
    fake = FakeVoyage()
    vector = await embedder_for(fake).embed_query("what are the fees?")
    assert len(vector) == DIMENSIONS
    assert fake.requests[0]["input_type"] == "query"
    assert fake.requests[0]["input"] == ["what are the fees?"]


@pytest.mark.anyio
async def test_many_texts_are_sent_in_batches_of_1000() -> None:
    fake = FakeVoyage()
    vectors = await embedder_for(fake).embed_documents([f"chunk {n}" for n in range(2100)])
    assert len(vectors) == 2100
    assert [len(request["input"]) for request in fake.requests] == [1000, 1000, 100]


@pytest.mark.anyio
async def test_busy_answers_are_tried_again() -> None:
    fake = FakeVoyage(statuses=[429, 502, 200])
    vectors = await embedder_for(fake).embed_documents(["fees"])
    assert len(vectors) == 1
    assert len(fake.requests) == 3


@pytest.mark.anyio
async def test_a_refusal_raises_without_the_key() -> None:
    fake = FakeVoyage(statuses=[401])
    with pytest.raises(EmbeddingError) as error:
        await embedder_for(fake).embed_documents(["fees"])
    assert "401" in str(error.value)
    assert KEY not in str(error.value)


@pytest.mark.anyio
async def test_vectors_of_the_wrong_size_are_refused() -> None:
    fake = FakeVoyage(dimensions=512)
    with pytest.raises(EmbeddingError, match="1024"):
        await embedder_for(fake).embed_documents(["fees"])


@pytest.mark.anyio
async def test_no_texts_no_call() -> None:
    fake = FakeVoyage()
    assert await embedder_for(fake).embed_documents([]) == []
    assert fake.requests == []


def test_the_model_name_records_model_and_size() -> None:
    assert embedder_for(FakeVoyage()).model_name == "voyage-4/1024"
    assert embedder_for(FakeVoyage(), model="voyage-4-lite").model_name == "voyage-4-lite/1024"


def test_a_missing_key_is_refused_at_once() -> None:
    with pytest.raises(EmbeddingError, match="EMBEDDING_API_KEY"):
        VoyageEmbedder("")


def test_the_api_url_is_voyages() -> None:
    assert API_URL == "https://api.voyageai.com/v1/embeddings"
