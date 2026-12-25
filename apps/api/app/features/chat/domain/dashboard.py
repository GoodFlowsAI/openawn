"""What the owner's dashboard shows about chats: a list, one chat, and the counts."""

import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class ConversationSummary:
    id: uuid.UUID
    started_at: datetime
    last_message_at: datetime
    questions: int
    not_sure: int  # answers where the agent said it wasn't sure
    first_question: str | None


@dataclass(frozen=True)
class MessageView:
    role: str  # user or assistant
    content: str
    sources: list[dict]  # [{"url": ..., "title": ...}]
    not_sure: bool
    created_at: datetime


@dataclass(frozen=True)
class ChatStats:
    conversations: int
    questions: int
    answered_with_source: int
    not_sure: int


class UnknownConversationError(LookupError):
    pass
