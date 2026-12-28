"""Import a website: find its pages, then fetch, clean, chunk, embed and save them.

1. Find the pages (home page fetched, robots.txt, sitemaps), up to the agent's limit.
2. Save the home page first and name the agent after it, so the owner can start
   chatting while the rest loads (progress.home_page_done).
3. Record the URLs that won't be fetched (not web pages, blocked by robots.txt).
4. The other pages in batches of 25: fetch together, embed together, save one by one.
5. Re-sync: delete pages saved before that the sitemap no longer lists, but only when
   every sitemap file was read. A sitemap that failed to load, or a site without one,
   deletes nothing.
6. The agent is ready if it has any indexed page, from this run or kept from an earlier
   one, and failed if it has none.

The same run is the first import and every re-sync. Safe to run again (a retry, or
a worker that died): pages are saved by URL and replace their chunks, and a page
whose text hasn't changed isn't embedded again. A page that can't be fetched for now
keeps its saved copy (read_page.py) and counts as failed in the progress.
"""

from dataclasses import replace
from datetime import datetime
from itertools import batched

from app.features.crawl.domain.agent_site import AgentSite
from app.features.crawl.domain.page import SKIPPED, PageToSave
from app.features.crawl.domain.progress import DONE, IMPORTING, ImportProgress
from app.features.crawl.domain.site_name import name_from_title
from app.features.crawl.usecases.embed_pages import embed_pages
from app.features.crawl.usecases.ports import Agents, PageRepo, ReportProgress
from app.features.crawl.usecases.read_page import read_page
from app.rag.embeddings.embedder import Embedder
from app.rag.loaders.fetch import Fetcher, FetchResult
from app.rag.loaders.find_pages import find_pages
from app.rag.loaders.site import normalise_url

BATCH_SIZE = 25


class SiteImport:
    """One run of the import for one agent. Holds what the steps share."""

    def __init__(
        self,
        site: AgentSite,
        agents: Agents,
        pages: PageRepo,
        fetcher: Fetcher,
        embedder: Embedder,
        report: ReportProgress,
    ) -> None:
        self.site = site
        self.agents = agents
        self.pages = pages
        self.fetcher = fetcher
        self.embedder = embedder
        self.report = report
        self.progress = ImportProgress()
        self.saved_hashes: dict[str, str] = {}
        self.seen_hashes: dict[str, str] = {}

    async def run(self) -> ImportProgress:
        await self.report(self.progress.as_dict())
        found = await find_pages(self.fetcher, self.site.site_url)
        self.saved_hashes = await self.pages.saved_hashes(self.site.agent_id)

        home_url = normalise_url(found.home.final_url)
        others = [url for url in found.page_urls if url != home_url]
        others = others[: max(self.site.page_limit - 1, 0)]
        self.progress.stage = IMPORTING
        self.progress.pages_total = 1 + len(others)
        self.progress.urls_skipped = len(found.skipped)

        home = replace(found.home, url=home_url)
        [home_page] = await self.save_batch([home], found.lastmod)
        await self.agents.name(self.site.agent_id, name_from_title(home_page.title, home_url))
        self.progress.home_page_done = True
        await self.report(self.progress.as_dict())

        for skipped in found.skipped:
            page = PageToSave(skipped.url, SKIPPED, skipped.reason)
            await self.pages.save_page(self.site.agent_id, page)

        for batch in batched(others, BATCH_SIZE):
            results = await self.fetcher.fetch_pages(list(batch), found.site_url)
            await self.save_batch(results, found.lastmod)
            await self.report(self.progress.as_dict())

        if found.sitemap_complete:
            keep = {home_url, *others, *(skipped.url for skipped in found.skipped)}
            removed = await self.pages.delete_missing(self.site.agent_id, keep)
            self.progress.pages_removed = removed

        counts = await self.pages.count_pages(self.site.agent_id)
        await self.agents.finish_import(self.site.agent_id, counts.indexed)
        self.progress.stage = DONE
        await self.report(self.progress.as_dict())
        return self.progress

    async def save_batch(
        self, results: list[FetchResult], lastmod: dict[str, datetime]
    ) -> list[PageToSave]:
        reads = [
            read_page(result, lastmod.get(result.url), self.saved_hashes, self.seen_hashes)
            for result in results
        ]
        pages = await embed_pages(self.embedder, reads)
        for page in pages:
            if not page.keep_saved:
                await self.pages.save_page(self.site.agent_id, page)
            self.progress.count(page)
        return pages


async def import_site(
    site: AgentSite,
    agents: Agents,
    pages: PageRepo,
    fetcher: Fetcher,
    embedder: Embedder,
    report: ReportProgress,
) -> ImportProgress:
    """Raises UrlRefusedError or SiteUnreachableError (rag/loaders) when the home page
    can't be used, and EmbeddingError when the embedder fails; the job then retries."""
    return await SiteImport(site, agents, pages, fetcher, embedder, report).run()
