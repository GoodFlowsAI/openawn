"""Request and response bodies of the chat routes."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.features.chat.domain.question import MAX_CHARS


class AskBody(BaseModel):
    question: str = Field(min_length=1, max_length=MAX_CHARS * 2)
    # The widget's random id for this browser (letters, digits, - and _).
    visitor_id: str = Field(min_length=8, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    conversation_id: uuid.UUID | None = None


class WidgetSettingsResponse(BaseModel):
    name: str
    site_host: str
    greeting: str
    color: str
    position: str  # right or left
    starter_questions: list[str]


class ConversationResponse(BaseModel):
    id: uuid.UUID
    started_at: datetime
    last_message_at: datetime
    questions: int
    not_sure: int
    first_question: str | None


class MessageResponse(BaseModel):
    role: str
    content: str
    sources: list[dict]
    not_sure: bool
    created_at: datetime


class ChatStatsResponse(BaseModel):
    conversations: int
    questions: int
    answered_with_source: int
    not_sure: int
