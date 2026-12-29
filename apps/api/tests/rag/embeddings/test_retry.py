import httpx2
import pytest

from app.rag.embeddings.retry import send_with_retries


class Recorder:
    def __init__(self, answers: list[httpx2.Response | Exception]) -> None:
        self.answers = answers
        self.calls = 0
        self.waits: list[float] = []

    async def send(self) -> httpx2.Response:
        answer = self.answers[min(self.calls, len(self.answers) - 1)]
        self.calls += 1
        if isinstance(answer, Exception):
            raise answer
        return answer

    async def sleep(self, seconds: float) -> None:
        self.waits.append(seconds)


@pytest.mark.anyio
async def test_busy_then_fine() -> None:
    recorder = Recorder([httpx2.Response(429), httpx2.Response(503), httpx2.Response(200)])
    response = await send_with_retries(recorder.send, recorder.sleep)
    assert response.status_code == 200
    assert recorder.waits == [1, 2]


@pytest.mark.anyio
async def test_retry_after_is_obeyed_up_to_a_minute() -> None:
    recorder = Recorder(
        [
            httpx2.Response(429, headers={"retry-after": "7"}),
            httpx2.Response(429, headers={"retry-after": "3600"}),
            httpx2.Response(200),
        ]
    )
    await send_with_retries(recorder.send, recorder.sleep)
    assert recorder.waits == [7, 60]


@pytest.mark.anyio
async def test_a_timeout_is_tried_again() -> None:
    recorder = Recorder([httpx2.ReadTimeout("slow"), httpx2.Response(200)])
    response = await send_with_retries(recorder.send, recorder.sleep)
    assert response.status_code == 200


@pytest.mark.anyio
async def test_gives_up_after_five_tries_and_returns_the_last_answer() -> None:
    recorder = Recorder([httpx2.Response(500)])
    response = await send_with_retries(recorder.send, recorder.sleep)
    assert response.status_code == 500
    assert recorder.calls == 5
    assert recorder.waits == [1, 2, 4, 8]


@pytest.mark.anyio
async def test_a_bad_request_is_not_tried_again() -> None:
    for status in (400, 401, 403):
        recorder = Recorder([httpx2.Response(status)])
        response = await send_with_retries(recorder.send, recorder.sleep)
        assert response.status_code == status
        assert recorder.calls == 1
