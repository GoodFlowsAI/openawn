"""One chunk of a page: what gets embedded, searched and cited."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Chunk:
    position: int  # order inside the page, from 0
    heading: str | None  # heading path, for example "Admissions > Fees"; None before any heading
    text: str
    token_count: int
