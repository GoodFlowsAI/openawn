"""A chunk found for a question: what the answer step reads and cites."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Passage:
    chunk_id: int
    url: str  # the page to cite
    title: str
    heading: str | None  # for example "Admissions > Fees"
    content: str
    score: float = 0.0  # set by fusion: higher is better
