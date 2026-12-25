"""Answers from a Claude model, streamed, through the official Anthropic SDK."""

from collections.abc import AsyncIterator

import anthropic

from app.rag.answer.model import AnswerModelError

# A short answer: long enough for a list of a few items, short enough to stay cheap.
MAX_TOKENS = 1024
# A visitor is waiting: give up on a stuck request rather than leave them hanging.
TIMEOUT = anthropic.Timeout(30.0, connect=5.0)


class ClaudeModel:
    def __init__(
        self,
        api_key: str,
        model: str,
        http_client: anthropic.DefaultAsyncHttpxClient | None = None,  # tests: a mock
    ) -> None:
        self.model_name = model
        # max_retries: the SDK retries rate limits, overloads and dropped connections.
        self.client = anthropic.AsyncAnthropic(
            api_key=api_key, timeout=TIMEOUT, max_retries=2, http_client=http_client
        )

    async def stream(self, system: str, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        try:
            async with self.client.messages.stream(
                model=self.model_name,
                max_tokens=MAX_TOKENS,
                system=system,
                messages=messages,  # type: ignore[arg-type]
                # Looking up facts in given text needs no long reasoning, and a
                # visitor sees the first words sooner. The eval can raise both.
                thinking={"type": "disabled"},
                output_config={"effort": "low"},
            ) as stream:
                async for text in stream.text_stream:
                    yield text
                final = await stream.get_final_message()
        except anthropic.APIStatusError as error:
            raise AnswerModelError(f"Claude API error {error.status_code}") from error
        except anthropic.APIConnectionError as error:
            raise AnswerModelError("Could not reach the Claude API") from error
        if final.stop_reason == "refusal":
            raise AnswerModelError("Claude declined to answer")
