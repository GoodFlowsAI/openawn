"""What the chat use cases need from outside, written as interfaces.

app/links.py reaches the agents and crawl features through their use cases;
repo/chat_repo.py implements ChatRepo on Postgres. Tests use fakes.
"""

import uuid
from collections.abc import Callable
from typing import Protocol

from app.features.chat.domain.chat_agent import ChatAgent
from app.features.chat.domain.limits import RecentCounts
from app.rag.answer.answer import Turn
from app.rag.answer.events import Source
from app.rag.answer.model import AnswerModel
from app.rag.retrieval.passage import Passage

MakeAnswerModel = Callable[[], AnswerModel]


class ChatAgents(Protocol):
    async def get(self, agent_id: uuid.UUID) -> ChatAgent | None: ...


class Search(Protocol):
    async def search(self, agent_id: uuid.UUID, question: str) -> list[Passage]:
        """The agent's chunks that may answer the question, best first."""


class ChatRepo(Protocol):
    async def conversation(
        self, agent_id: uuid.UUID, conversation_id: uuid.UUID | None, visitor_id: str, ip_hash: str
    ) -> uuid.UUID:
        """The visitor's conversation with this agent, or a new one when the id is
        missing or belongs to another agent or visitor."""

    async def history(self, conversation_id: uuid.UUID) -> list[Turn]:
        """Messages so far, oldest first."""

    async def add_message(
        self,
        conversation_id: uuid.UUID,
        role: str,
        text: str,
        sources: tuple[Source, ...] = (),
        not_sure: bool = False,
    ) -> None: ...

    async def recent_counts(
        self, agent_id: uuid.UUID, visitor_id: str, ip_hash: str
    ) -> RecentCounts:
        """Visitor questions in the last hour: by this visitor, this IP, to this agent."""
