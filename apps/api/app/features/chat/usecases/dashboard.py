"""The owner's view of the chats: list, one conversation, and the counts."""

import uuid

from app.features.chat.domain.dashboard import (
    ChatStats,
    ConversationSummary,
    MessageView,
    UnknownConversationError,
)
from app.features.chat.usecases.ports import ChatRepo


async def list_conversations(chats: ChatRepo, agent_id: uuid.UUID) -> list[ConversationSummary]:
    return await chats.conversations_of(agent_id)


async def read_conversation(
    chats: ChatRepo, agent_id: uuid.UUID, conversation_id: uuid.UUID
) -> list[MessageView]:
    """Raises UnknownConversationError unless the conversation is this agent's."""
    messages = await chats.messages_of(agent_id, conversation_id)
    if messages is None:
        raise UnknownConversationError(conversation_id)
    return messages


async def chat_stats(chats: ChatRepo, agent_id: uuid.UUID) -> ChatStats:
    return await chats.stats(agent_id)
