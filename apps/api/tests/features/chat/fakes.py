"""In-memory stand-ins for the chat's ports."""

import uuid
from dataclasses import dataclass, field

from app.features.chat.domain.chat_agent import ChatAgent
from app.features.chat.domain.limits import RecentCounts
from app.rag.answer.answer import Turn
from app.rag.answer.events import Source
from app.rag.retrieval.passage import Passage

AGENT = ChatAgent(uuid.uuid4(), "Green Valley School", "https://www.greenvalley.edu/")


class FakeChatAgents:
    def __init__(self, *agents: ChatAgent) -> None:
        self.agents = {agent.id: agent for agent in agents or (AGENT,)}
        self.seen: list[tuple[uuid.UUID, str]] = []

    async def get(self, agent_id: uuid.UUID) -> ChatAgent | None:
        return self.agents.get(agent_id)

    async def seen_on(self, agent_id: uuid.UUID, page_host: str) -> None:
        self.seen.append((agent_id, page_host))


@dataclass
class Saved:
    conversation_id: uuid.UUID
    role: str
    text: str
    sources: tuple[Source, ...]
    not_sure: bool


@dataclass
class FakeChatRepo:
    counts: RecentCounts = field(default_factory=lambda: RecentCounts(0, 0, 0))
    messages: list[Saved] = field(default_factory=list)
    conversations: set[uuid.UUID] = field(default_factory=set)

    async def conversation(self, agent_id, conversation_id, visitor_id, ip_hash) -> uuid.UUID:
        if conversation_id in self.conversations:
            return conversation_id
        new = uuid.uuid4()
        self.conversations.add(new)
        return new

    async def history(self, conversation_id) -> list[Turn]:
        return [Turn(m.role, m.text) for m in self.messages if m.conversation_id == conversation_id]

    async def add_message(self, conversation_id, role, text, sources=(), not_sure=False) -> None:
        self.messages.append(Saved(conversation_id, role, text, sources, not_sure))

    async def recent_counts(self, agent_id, visitor_id, ip_hash) -> RecentCounts:
        return self.counts


class FakeSearch:
    def __init__(self, passages: list[Passage] | None = None, error: Exception | None = None):
        self.passages = passages or []
        self.error = error
        self.questions: list[str] = []

    async def search(self, agent_id: uuid.UUID, question: str) -> list[Passage]:
        self.questions.append(question)
        if self.error:
            raise self.error
        return self.passages


def fees_page() -> Passage:
    return Passage(1, "https://www.greenvalley.edu/fees", "Fees", None, "Fees are 500 a term.")
