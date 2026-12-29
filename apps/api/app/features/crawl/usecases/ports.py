"""What the crawl use cases need from outside, written as interfaces.

app/agents_link.py implements Agents through the agents feature's use cases;
repo/page_repo.py implements PageRepo on Postgres. Tests use fakes.
"""

import uuid
from collections.abc import Awaitable, Callable
from typing import Any, Protocol

from app.features.crawl.domain.agent_site import AgentSite
from app.features.crawl.domain.page import PageToSave
from app.features.crawl.domain.page_list import PageCounts, PageSummary
from app.rag.embeddings.embedder import Embedder
from app.rag.retrieval.passage import Passage

# Saves the import's progress on its job, for the progress screen.
ReportProgress = Callable[[dict[str, Any]], Awaitable[None]]
# Model name (agents.embedding_model) -> embedder. The app reads the key from the settings.
MakeEmbedder = Callable[[str], Embedder]


class Agents(Protocol):
    async def site_of(self, agent_id: uuid.UUID) -> AgentSite | None:
        """None if there is no such agent."""

    async def name(self, agent_id: uuid.UUID, name: str) -> None:
        """Name the agent, unless the owner already did."""

    async def finish_import(self, agent_id: uuid.UUID, pages_indexed: int) -> str:
        """pages_indexed: all the agent has. ready if there are any, else failed.
        Returns the status."""

    async def give_up(self, agent_id: uuid.UUID) -> None:
        """The import's last attempt failed. A first import becomes failed; an agent
        that was ready stays ready and keeps answering from the pages it has."""


class PageRepo(Protocol):
    async def saved_hashes(self, agent_id: uuid.UUID) -> dict[str, str]:
        """url -> content_hash of the agent's indexed pages, to skip unchanged ones."""

    async def save_page(self, agent_id: uuid.UUID, page: PageToSave) -> None:
        """Save one page and replace its chunks, in one transaction.

        An unchanged page keeps its chunks. A skipped or failed page loses them:
        a page that is gone or empty must not keep answering questions. Don't call this
        for a page marked keep_saved.
        """

    async def delete_missing(self, agent_id: uuid.UUID, keep_urls: set[str]) -> int:
        """Delete the agent's pages (and chunks) not in keep_urls. Returns how many."""

    async def list_pages(self, agent_id: uuid.UUID) -> list[PageSummary]:
        """In import order: home page first."""

    async def count_pages(self, agent_id: uuid.UUID) -> PageCounts: ...


class ChunkSearch(Protocol):
    """Search one agent's chunks. Never returns another agent's chunks."""

    async def by_vector(
        self, agent_id: uuid.UUID, vector: list[float], limit: int
    ) -> list[Passage]:
        """Closest chunks first (cosine distance)."""

    async def by_text(self, agent_id: uuid.UUID, question: str, limit: int) -> list[Passage]:
        """Full-text matches, best first. Empty when the question has no words."""
