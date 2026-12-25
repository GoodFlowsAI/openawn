import json

import anthropic
import httpx2
import pytest

from app.rag.answer.by_name import answer_model_for
from app.rag.answer.claude import ClaudeModel
from app.rag.answer.fake import FakeModel
from app.rag.answer.model import AnswerModelError
from app.rag.answer.prompt import user_turn
from tests.rag.answer.helpers import passage

pytestmark = pytest.mark.anyio


def sse(stop_reason: str, texts: list[str]) -> bytes:
    """A streamed Messages API reply, as the server sends it."""
    events = [
        ("message_start", {"type": "message_start", "message": {
            "id": "msg_1", "type": "message", "role": "assistant", "model": "claude-haiku-5-5",
            "content": [], "stop_reason": None, "stop_sequence": None,
            "usage": {"input_tokens": 10, "output_tokens": 1}}}),
        ("content_block_start", {"type": "content_block_start", "index": 0,
                                 "content_block": {"type": "text", "text": ""}}),
        *[("content_block_delta", {"type": "content_block_delta", "index": 0,
                                   "delta": {"type": "text_delta", "text": t}}) for t in texts],
        ("content_block_stop", {"type": "content_block_stop", "index": 0}),
        ("message_delta", {"type": "message_delta",
                           "delta": {"stop_reason": stop_reason, "stop_sequence": None},
                           "usage": {"output_tokens": 5}}),
        ("message_stop", {"type": "message_stop"}),
    ]  # fmt: skip
    return "".join(f"event: {name}\ndata: {json.dumps(data)}\n\n" for name, data in events).encode()


def claude(handler) -> ClaudeModel:
    client = anthropic.DefaultAsyncHttpxClient(transport=httpx2.MockTransport(handler))
    return ClaudeModel("test-key", "claude-haiku-5-5", http_client=client)


async def collect(model) -> str:
    return "".join(
        [piece async for piece in model.stream("rules", [{"role": "user", "content": "q"}])]
    )


async def test_claude_streams_the_text_and_sends_the_settings() -> None:
    sent = {}

    def handler(request: httpx2.Request) -> httpx2.Response:
        sent.update(json.loads(request.content))
        sent["auth"] = request.headers["authorization"]
        body = sse("end_turn", ["Fees are ", "500 [1]."])
        return httpx2.Response(200, content=body, headers={"content-type": "text/event-stream"})

    assert await collect(claude(handler)) == "Fees are 500 [1]."
    assert sent["model"] == "claude-haiku-5-5"
    assert sent["system"] == "rules"
    assert sent["stream"] is True
    assert sent["auth"] == "Bearer test-key"


async def test_claude_refusal_is_an_error() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, content=sse("refusal", []),
                               headers={"content-type": "text/event-stream"})  # fmt: skip

    with pytest.raises(AnswerModelError, match="declined"):
        await collect(claude(handler))


async def test_claude_bad_key_is_an_error_without_the_key() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(401, json={"type": "error", "error": {
            "type": "authentication_error", "message": "invalid x-api-key"}})  # fmt: skip

    with pytest.raises(AnswerModelError, match="401") as caught:
        await collect(claude(handler))
    assert "test-key" not in str(caught.value)


async def test_fake_model_quotes_its_first_source() -> None:
    turn = user_turn("Site", [passage(1, "Fees are 500 & due in June. Buses are free.")], "Fees?")

    reply = "".join(
        [p async for p in FakeModel().stream("rules", [{"role": "user", "content": turn}])]
    )

    assert reply == "Fees are 500 & due in June. [1]"


def test_models_by_name() -> None:
    assert isinstance(answer_model_for("fake", ""), FakeModel)
    assert isinstance(answer_model_for("claude-haiku-5-5", "key"), ClaudeModel)
    with pytest.raises(AnswerModelError, match="LLM_API_KEY"):
        answer_model_for("claude-haiku-5-5", "")
    with pytest.raises(AnswerModelError, match="Unknown"):
        answer_model_for("gpt-5", "key")
