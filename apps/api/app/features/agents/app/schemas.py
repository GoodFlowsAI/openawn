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
    color: str | None  # None: the widget's default
    greeting: str | None  # None: the widget's default
    position: str
    starter_questions: list[str]
    live_at: datetime | None  # first seen on the agent's own site
    install_snippet: str  # the line to paste before </body>


class SettingsRequest(BaseModel):
    """PATCH /agents/{agent_id}: only the fields sent change."""

    name: str | None = Field(default=None, max_length=200)
    color: str | None = Field(default=None, max_length=20, examples=["#C8F051"])
    greeting: str | None = Field(default=None, max_length=1000)
    position: str | None = Field(default=None, examples=["right"])
    starter_questions: list[str] | None = Field(default=None, max_length=20)


class InstallEmailRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
