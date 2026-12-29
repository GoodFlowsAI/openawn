"""What the owner sees of an agent's pages."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class PageSummary:
    url: str
    title: str | None
    status: str  # indexed, skipped or failed
    reason: str | None
    http_status: int | None
    chunk_count: int
    fetched_at: datetime | None


@dataclass(frozen=True)
class PageCounts:
    indexed: int = 0
    skipped: int = 0
    failed: int = 0
    chunks: int = 0
