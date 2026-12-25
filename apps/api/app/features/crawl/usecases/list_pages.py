"""The page list: every page found for an agent, with why it was skipped or failed."""

import uuid

from app.features.crawl.domain.agent_site import UnknownAgentError
from app.features.crawl.domain.page_list import PageSummary
from app.features.crawl.usecases.ports import Agents, PageRepo


async def list_pages(agents: Agents, pages: PageRepo, agent_id: uuid.UUID) -> list[PageSummary]:
    if await agents.site_of(agent_id) is None:
        raise UnknownAgentError(agent_id)
    return await pages.list_pages(agent_id)
