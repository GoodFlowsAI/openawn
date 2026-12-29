"""Page and chunk counts for one agent. The agents feature shows them on GET /agents/{id}."""

import uuid

from app.features.crawl.domain.page_list import PageCounts
from app.features.crawl.usecases.ports import PageRepo


async def count_pages(pages: PageRepo, agent_id: uuid.UUID) -> PageCounts:
    return await pages.count_pages(agent_id)
