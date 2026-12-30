"""An answer model with no key and no cost, for local tries and tests.

It quotes the first sentence of source [1] and cites it: enough to see the whole
chat work end to end. It never says NOT_SURE on its own; tests that need that
pass their own reply. Never use it for a real site.
"""

import re
from collections.abc import AsyncIterator
from html import unescape

from app.rag.answer.prompt import NOT_SURE

_FIRST_SOURCE = re.compile(
    r'<source number="1"[^>]*>\n(?:Section: [^\n]*\n)?(.*?)\n</source>', re.S
)


class FakeModel:
    model_name = "fake"

    def __init__(self, reply: str | None = None) -> None:
        self.reply = reply  # a fixed reply, for tests
        self.calls: list[tuple[str, list[dict[str, str]]]] = []

    async def stream(self, system: str, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        self.calls.append((system, messages))
        reply = self.reply
        if reply is None:
            reply = _quote_first_source(messages[-1]["content"])
        for word in re.findall(r"\S+\s*", reply):
            yield word


def _quote_first_source(user_turn: str) -> str:
    match = _FIRST_SOURCE.search(user_turn)
    if not match:
        return NOT_SURE
    text = unescape(match.group(1).strip())
    sentence = re.split(r"(?<=[.!?।])\s", text, maxsplit=1)[0]
    return f"{sentence} [1]"
