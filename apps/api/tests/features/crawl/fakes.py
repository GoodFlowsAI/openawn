"""In-memory Agents and PageRepo for import tests. Both write to one events list,
so a test can check what happened in which order."""

import uuid
from dataclasses import dataclass, field
from typing import Any

from app.features.crawl.domain.agent_site import AgentSite
from app.features.crawl.domain.page import INDEXED, PageToSave
from app.features.crawl.domain.page_list import PageCounts, PageSummary


@dataclass
class Events:
    log: list[tuple[str, Any]] = field(default_factory=list)

    async def report(self, progress: dict[str, Any]) -> None:
        self.log.append(("progress", dict(progress)))

    def index_of(self, kind: str, matches: Any = None) -> int:
        for i, (event_kind, value) in enumerate(self.log):
            if event_kind == kind and (matches is None or matches(value)):
                return i
        raise LookupError(kind)


class FakeAgents:
    def __init__(self, events: Events) -> None:
        self.events = events
        self.names: dict[uuid.UUID, str] = {}
        self.statuses: dict[uuid.UUID, str] = {}
        self.sites: dict[uuid.UUID, AgentSite] = {}

    async def site_of(self, agent_id: uuid.UUID) -> AgentSite | None:
        return self.sites.get(agent_id)

    async def name(self, agent_id: uuid.UUID, name: str) -> None:
        self.events.log.append(("name", name))
        self.names.setdefault(agent_id, name)

    async def finish_import(self, agent_id: uuid.UUID, pages_indexed: int) -> str:
        status = "ready" if pages_indexed > 0 else "failed"
        self.events.log.append(("finish", status))
        self.statuses[agent_id] = status
        return status

    async def give_up(self, agent_id: uuid.UUID) -> None:
        if self.statuses.get(agent_id, "importing") == "importing":
            self.statuses[agent_id] = "failed"


class FakePageRepo:
    def __init__(self, events: Events) -> None:
        self.events = events
        self.pages: dict[str, PageToSave] = {}

    async def saved_hashes(self, agent_id: uuid.UUID) -> dict[str, str]:
        return {
            url: page.content_hash
            for url, page in self.pages.items()
            if page.status == INDEXED and page.chunks and page.content_hash
        }

    async def save_page(self, agent_id: uuid.UUID, page: PageToSave) -> None:
        self.events.log.append(("page", page.url))
        if page.unchanged:
            old = self.pages[page.url]
            self.pages[page.url] = PageToSave(**{**page.__dict__, "chunks": old.chunks})
        else:
            self.pages[page.url] = page

    async def delete_missing(self, agent_id: uuid.UUID, keep_urls: set[str]) -> int:
        gone = [url for url in self.pages if url not in keep_urls]
        for url in gone:
            del self.pages[url]
        return len(gone)

    async def list_pages(self, agent_id: uuid.UUID) -> list[PageSummary]:
        return [
            PageSummary(p.url, p.title, p.status, p.reason, p.http_status, len(p.chunks), None)
            for p in self.pages.values()
        ]

    async def count_pages(self, agent_id: uuid.UUID) -> PageCounts:
        statuses = [page.status for page in self.pages.values()]
        return PageCounts(
            indexed=statuses.count("indexed"),
            skipped=statuses.count("skipped"),
            failed=statuses.count("failed"),
            chunks=sum(len(page.chunks) for page in self.pages.values()),
        )
