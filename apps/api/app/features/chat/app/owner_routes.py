"""The owner's dashboard: conversations and counts. Owner only (or anyone while the
agent isn't saved to an account), like the rest of the dashboard."""

import uuid
from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from app.features.agents.app.dependencies import managed_agent
from app.features.agents.domain.agent import Agent
from app.features.chat.app.dependencies import chat_repo
from app.features.chat.app.schemas import ChatStatsResponse, ConversationResponse, MessageResponse
from app.features.chat.domain.dashboard import UnknownConversationError
from app.features.chat.usecases.dashboard import chat_stats, list_conversations, read_conversation
from app.features.chat.usecases.ports import ChatRepo

router = APIRouter(prefix="/agents/{agent_id}", tags=["dashboard"])
Owned = Annotated[Agent, Depends(managed_agent)]
Chats = Annotated[ChatRepo, Depends(chat_repo)]


@router.get("/conversations", response_model=list[ConversationResponse])
async def conversations(agent: Owned, chats: Chats) -> list[ConversationResponse]:
    return [ConversationResponse(**asdict(c)) for c in await list_conversations(chats, agent.id)]


@router.get("/conversations/{conversation_id}", response_model=list[MessageResponse])
async def conversation(
    agent: Owned, chats: Chats, conversation_id: uuid.UUID
) -> list[MessageResponse]:
    try:
        messages = await read_conversation(chats, agent.id, conversation_id)
    except UnknownConversationError:
        raise HTTPException(status_code=404, detail="Conversation not found") from None
    return [MessageResponse(**asdict(m)) for m in messages]


@router.get("/stats", response_model=ChatStatsResponse)
async def stats(agent: Owned, chats: Chats) -> ChatStatsResponse:
    return ChatStatsResponse(**asdict(await chat_stats(chats, agent.id)))
