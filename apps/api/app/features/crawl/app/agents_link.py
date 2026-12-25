"""The crawl's Agents port, through the agents feature's use cases (never its tables)."""

import uuid

from app.features.agents.domain.agent import AgentNotFoundError
from app.features.agents.usecases.finish_import import finish_import
from app.features.agents.usecases.get_agent import get_agent
from app.features.agents.usecases.give_up_import import give_up_import
from app.features.agents.usecases.name_agent import name_agent
from app.features.agents.usecases.ports import AgentRepo
from app.features.crawl.domain.agent_site import AgentSite


class AgentsThroughUsecases:
    """Implements crawl/usecases/ports.py Agents."""

    def __init__(self, repo: AgentRepo) -> None:
        self.repo = repo

    async def site_of(self, agent_id: uuid.UUID) -> AgentSite | None:
        try:
            agent = await get_agent(self.repo, agent_id)
        except AgentNotFoundError:
            return None
        return AgentSite(agent.id, agent.site_url, agent.page_limit, agent.embedding_model)

    async def name(self, agent_id: uuid.UUID, name: str) -> None:
        await name_agent(self.repo, agent_id, name)

    async def finish_import(self, agent_id: uuid.UUID, pages_indexed: int) -> str:
        return await finish_import(self.repo, agent_id, pages_indexed)

    async def give_up(self, agent_id: uuid.UUID) -> None:
        await give_up_import(self.repo, agent_id)
