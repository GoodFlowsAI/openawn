"""Accept a visitor's question: check it and the limits, then save it.

Runs before the answer streams, so a refused question gets a plain HTTP error.
"""

import uuid
from dataclasses import dataclass

from app.features.chat.domain.chat_agent import ChatAgent, UnknownAgentError
from app.features.chat.domain.limits import check_limits
from app.features.chat.domain.question import clean_question
from app.features.chat.usecases.ports import ChatAgents, ChatRepo
from app.rag.answer.answer import Turn

USER = "user"
ASSISTANT = "assistant"


@dataclass(frozen=True)
class Visitor:
    id: str  # random, kept by the widget in the browser
    ip_hash: str  # never the IP itself


@dataclass(frozen=True)
class StartedTurn:
    agent: ChatAgent
    conversation_id: uuid.UUID
    question: str
    history: list[Turn]  # before this question


async def start_turn(
    agent_id: uuid.UUID,
    question: str,
    conversation_id: uuid.UUID | None,
    visitor: Visitor,
    agents: ChatAgents,
    repo: ChatRepo,
) -> StartedTurn:
    agent = await agents.get(agent_id)
    if agent is None:
        raise UnknownAgentError(agent_id)
    question = clean_question(question)
    check_limits(await repo.recent_counts(agent_id, visitor.id, visitor.ip_hash))

    conversation_id = await repo.conversation(
        agent_id, conversation_id, visitor.id, visitor.ip_hash
    )
    history = await repo.history(conversation_id)
    await repo.add_message(conversation_id, USER, question)
    return StartedTurn(agent, conversation_id, question, history)
