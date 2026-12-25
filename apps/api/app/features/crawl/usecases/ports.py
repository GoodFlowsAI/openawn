"""What the crawl use cases need from outside, written as interfaces.

app/agents_link.py implements Agents through the agents feature's use cases;
repo/page_repo.py implements PageRepo on Postgres. Tests use fakes.
"""

import uuid
from collections.abc import Awaitable, Callable
from typing import Any, Protocol

from app.features.crawl.domain.agent_site import AgentSite
from app.features.crawl.domain.page import PageToSave

# Saves the import's progress on its job, for the progress screen.
ReportProgress = Callable[[dict[str, Any]], Awaitable[None]]


class Agents(Protocol):
    async def site_of(self, agent_id: uuid.UUID) -> AgentSite: ...

    async def name(self, agent_id: uuid.UUID, name: str) -> None:
        """Name the agent, unless the owner already did."""

    async def finish_import(self, agent_id: uuid.UUID, pages_indexed: int) -> str:
        """ready if a page was indexed, else failed. Returns the status."""


class PageRepo(Protocol):
    async def saved_hashes(self, agent_id: uuid.UUID) -> dict[str, str]:
        """url -> content_hash of the agent's indexed pages, to skip unchanged ones."""

    async def save_page(self, agent_id: uuid.UUID, page: PageToSave) -> None:
        """Save one page and replace its chunks, in one transaction.

        An unchanged page keeps its chunks. A skipped or failed page loses them:
        a page that is gone or empty must not keep answering questions.
        """
