"""Request and response bodies for the crawl routes."""

from datetime import datetime

from pydantic import BaseModel


class ResyncResponse(BaseModel):
    job_id: int  # poll GET /jobs/{job_id}


class PageResponse(BaseModel):
    url: str
    title: str | None
    status: str  # indexed, skipped or failed
    reason: str | None  # why skipped or failed, for example "http 404"
    http_status: int | None
    chunk_count: int
    fetched_at: datetime | None
