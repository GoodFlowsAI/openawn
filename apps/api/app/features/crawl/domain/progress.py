"""How far an import got, for the progress screen (saved in jobs.progress)."""

from dataclasses import asdict, dataclass
from typing import Any

from app.features.crawl.domain.page import FAILED, INDEXED, PageToSave

FINDING_PAGES = "finding_pages"
IMPORTING = "importing"
DONE = "done"


@dataclass
class ImportProgress:
    stage: str = FINDING_PAGES
    pages_total: int = 0  # pages to fetch, home page included
    pages_done: int = 0
    pages_indexed: int = 0
    pages_skipped: int = 0
    pages_failed: int = 0
    urls_skipped: int = 0  # found but not fetched: not web pages, or blocked by robots.txt
    pages_removed: int = 0  # saved before, no longer in the sitemap (re-sync)
    home_page_done: bool = False  # the screen can offer "Start chatting" from here on

    def count(self, page: PageToSave) -> None:
        self.pages_done += 1
        if page.status == INDEXED:
            self.pages_indexed += 1
        elif page.status == FAILED:
            self.pages_failed += 1
        else:
            self.pages_skipped += 1

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)
