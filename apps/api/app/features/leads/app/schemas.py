"""Request and response bodies for /agents/{agent_id}/leads."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class LeadRequest(BaseModel):
    visitor_id: str = Field(min_length=8, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    conversation_id: uuid.UUID | None = None
    name: str = Field(min_length=1, max_length=100)
    phone: str | None = Field(default=None, max_length=40)
    email: str | None = Field(default=None, max_length=254)
    question: str | None = Field(default=None, max_length=1000)  # what they asked


class LeadCreated(BaseModel):
    id: uuid.UUID


class LeadResponse(BaseModel):
    id: uuid.UUID
    conversation_id: uuid.UUID | None
    name: str
    phone: str | None
    email: str | None
    question: str | None
    created_at: datetime
    emailed_at: datetime | None
