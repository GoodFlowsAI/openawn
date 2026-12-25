"""The chat's ports for other features, through their use cases (never their tables)."""

import uuid
from datetime import UTC, datetime

from app.features.agents.domain.agent import AgentNotFoundError
from app.features.agents.usecases.get_agent import get_agent
from app.features.agents.usecases.go_live import note_widget_seen
from app.features.agents.usecases.ports import AgentRepo
from app.features.chat.domain.chat_agent import ChatAgent
from app.features.crawl.usecases.ports import Agents, ChunkSearch, MakeEmbedder
from app.features.crawl.usecases.search_site import search_site
from app.rag.retrieval.passage import Passage


class AgentsThroughUsecases:
    """Implements chat/usecases/ports.py ChatAgents."""

    def __init__(self, repo: AgentRepo) -> None:
        self.repo = repo

    async def get(self, agent_id: uuid.UUID) -> ChatAgent | None:
        try:
            agent = await get_agent(self.repo, agent_id)
        except AgentNotFoundError:
            return None
        return ChatAgent(
            agent.id,
            agent.name,
            agent.site_url,
            agent.color,
            agent.greeting,
            agent.position,
            agent.starter_questions,
            live=agent.live_at is not None,
        )

    async def seen_on(self, agent_id: uuid.UUID, page_host: str) -> None:
        await note_widget_seen(self.repo, agent_id, page_host, datetime.now(UTC))


class SearchThroughCrawl:
    """Implements chat/usecases/ports.py Search with the crawl's hybrid search."""

    def __init__(self, agents: Agents, chunks: ChunkSearch, make_embedder: MakeEmbedder) -> None:
        self.agents, self.chunks, self.make_embedder = agents, chunks, make_embedder

    async def search(self, agent_id: uuid.UUID, question: str) -> list[Passage]:
        return await search_site(agent_id, question, self.agents, self.chunks, self.make_embedder)
