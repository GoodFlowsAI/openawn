"""The chat's ports for other features, through their use cases (never their tables)."""

import uuid

from app.features.agents.domain.agent import AgentNotFoundError
from app.features.agents.usecases.get_agent import get_agent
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
        return ChatAgent(agent.id, agent.name, agent.site_url)


class SearchThroughCrawl:
    """Implements chat/usecases/ports.py Search with the crawl's hybrid search."""

    def __init__(self, agents: Agents, chunks: ChunkSearch, make_embedder: MakeEmbedder) -> None:
        self.agents, self.chunks, self.make_embedder = agents, chunks, make_embedder

    async def search(self, agent_id: uuid.UUID, question: str) -> list[Passage]:
        return await search_site(agent_id, question, self.agents, self.chunks, self.make_embedder)
