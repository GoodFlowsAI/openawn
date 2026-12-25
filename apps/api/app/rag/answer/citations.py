"""Read the [1], [2][3] or [1, 2] markers in an answer and map them to pages."""

import re

from app.rag.answer.events import Source
from app.rag.retrieval.passage import Passage

_MARKER = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")


def cited_numbers(text: str) -> list[int]:
    """Source numbers in the order they are first cited, each once."""
    numbers: list[int] = []
    for group in _MARKER.findall(text):
        for part in group.split(","):
            number = int(part)
            if number not in numbers:
                numbers.append(number)
    return numbers


def sources_for(text: str, passages: list[Passage]) -> tuple[Source, ...]:
    """The cited pages, each page once. Numbers that point at no passage are ignored.

    An answer that cites nothing still links its best passage's page: every answer
    shows at least one source.
    """
    cited = [passages[n - 1] for n in cited_numbers(text) if 1 <= n <= len(passages)]
    sources: list[Source] = []
    for passage in cited or passages[:1]:
        if all(source.url != passage.url for source in sources):
            sources.append(Source(passage.url, passage.title))
    return tuple(sources)


def without_markers(text: str) -> str:
    """The answer without its [n] markers (for chat history: old numbers mean nothing)."""
    return re.sub(r"\s*" + _MARKER.pattern, "", text)
