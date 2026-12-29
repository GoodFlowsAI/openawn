"""One page as the import saves it, with its chunks and their vectors."""

from dataclasses import dataclass
from datetime import datetime

INDEXED = "indexed"
SKIPPED = "skipped"
FAILED = "failed"

TOO_LITTLE_TEXT = "too little text"


@dataclass(frozen=True)
class ChunkToSave:
    position: int
    heading: str | None
    content: str
    token_count: int
    embedding: list[float]


@dataclass(frozen=True)
class PageToSave:
    url: str
    status: str  # indexed, skipped or failed
    reason: str | None = None  # why skipped or failed, for example "http 404"
    http_status: int | None = None
    title: str | None = None
    content: str | None = None  # cleaned Markdown
    content_hash: str | None = None
    sitemap_lastmod: datetime | None = None
    chunks: tuple[ChunkToSave, ...] = ()
    # Same text as the last import: keep the chunks already saved, embed nothing.
    unchanged: bool = False
    # Couldn't be fetched this time (site busy or down): leave the page we saved before as it is.
    keep_saved: bool = False
