"""Request and response bodies for /agents."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class CreateAgentRequest(BaseModel):
    site_url: str = Field(min_length=1, max_length=2048, examples=["https://example.com"])


class CreateAgentResponse(BaseModel):
    agent_id: uuid.UUID
    job_id: int  # poll GET /jobs/{job_id} for the import's progress


class PageCounts(BaseModel):
    indexed: int
    skipped: int
    failed: int
    chunks: int


class AgentResponse(BaseModel):
    id: uuid.UUID
    site_url: str
    name: str | None
    status: str  # importing, ready or failed
    page_limit: int
    embedding_model: str
    last_synced_at: datetime | None
    created_at: datetime
    pages: PageCounts
    claimed: bool  # saved to an owner's account
    yours: bool  # saved to the signed-in owner's account
