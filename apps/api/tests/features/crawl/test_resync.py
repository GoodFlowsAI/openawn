"""Re-sync: the same import run a second time on a site that changed."""

import uuid

import pytest

from app.features.crawl.domain.agent_site import AgentSite
from app.features.crawl.usecases.import_site import import_site
from app.rag.embeddings.fake import FakeEmbedder
from tests.features.crawl.fakes import Events, FakeAgents, FakePageRepo
from tests.features.crawl.school_site import content_page, school_site
from tests.rag.fixture_site import FixtureSite, Response, sitemap, sitemap_index, text
from tests.rag.loaders.helpers import fixture_fetcher


class Resync:
    def __init__(self, fixture: FixtureSite) -> None:
        self.fixture = fixture
        self.site = AgentSite(uuid.uuid4(), fixture.url + "/", 200, "fake/1024")
        self.events = Events()
        self.agents = FakeAgents(self.events)
        self.pages = FakePageRepo(self.events)
        self.embedder = FakeEmbedder()

    async def run(self):
        async with fixture_fetcher() as fetcher:
            return await import_site(
                self.site, self.agents, self.pages, fetcher, self.embedder, self.events.report
            )

    def url(self, path: str) -> str:
        return self.fixture.url + path

    def list_in_sitemap(self, paths: list[str]) -> None:
        self.fixture.routes["/sitemap.xml"] = sitemap([self.url(path) for path in paths])


@pytest.mark.anyio
async def test_only_the_changed_page_is_embedded_again() -> None:
    with school_site(pages=20) as fixture:
        resync = Resync(fixture)
        await resync.run()
        before = dict(resync.pages.pages)
        calls = len(resync.embedder.document_calls)

        fixture.routes["/page-3"] = content_page(333)
        await resync.run()

    new_calls = resync.embedder.document_calls[calls:]
    embedded = [text for call in new_calls for text in call]
    assert embedded and all("page 333" in text for text in embedded)
    changed = resync.url("/page-3")
    assert resync.pages.pages[changed].chunks != before[changed].chunks
    assert all(
        resync.pages.pages[url].chunks == page.chunks
        for url, page in before.items()
        if url != changed
    )


@pytest.mark.anyio
async def test_a_page_removed_from_the_sitemap_is_deleted() -> None:
    with school_site(pages=10) as fixture:
        resync = Resync(fixture)
        await resync.run()
        resync.list_in_sitemap(["/"] + [f"/page-{n}" for n in range(1, 10)])  # no /page-10
        progress = await resync.run()

    assert resync.url("/page-10") not in resync.pages.pages
    assert progress.pages_removed == 1
    assert len(resync.pages.pages) == 10


@pytest.mark.anyio
async def test_a_sitemap_that_fails_to_load_deletes_nothing() -> None:
    with school_site(pages=10) as fixture:
        resync = Resync(fixture)
        await resync.run()
        fixture.routes["/sitemap.xml"] = Response(b"busy", status=503)
        progress = await resync.run()  # falls back to the home page's links: none

    assert progress.pages_removed == 0
    assert len(resync.pages.pages) == 11


@pytest.mark.anyio
async def test_a_nested_sitemap_that_fails_deletes_nothing() -> None:
    with school_site(pages=10) as fixture:
        resync = Resync(fixture)
        fixture.routes["/sitemap.xml"] = sitemap_index(
            [resync.url("/first.xml"), resync.url("/second.xml")]
        )
        fixture.routes["/first.xml"] = sitemap([resync.url(f"/page-{n}") for n in range(1, 6)])
        fixture.routes["/second.xml"] = sitemap([resync.url(f"/page-{n}") for n in range(6, 11)])
        await resync.run()
        assert len(resync.pages.pages) == 11

        fixture.routes["/second.xml"] = Response(b"busy", status=503)
        progress = await resync.run()

    assert progress.pages_removed == 0
    assert len(resync.pages.pages) == 11  # /page-6 to /page-10 are kept


@pytest.mark.anyio
async def test_a_page_that_is_gone_loses_its_chunks_and_counts_as_failed() -> None:
    with school_site(pages=5) as fixture:
        resync = Resync(fixture)
        await resync.run()
        del fixture.routes["/page-2"]
        progress = await resync.run()

    page = resync.pages.pages[resync.url("/page-2")]
    assert (page.status, page.reason, page.chunks) == ("failed", "http 404", ())
    assert progress.pages_failed == 1


@pytest.mark.anyio
@pytest.mark.parametrize("status", [429, 403, 500, 503])
async def test_a_page_that_fails_for_now_keeps_its_answers(status: int) -> None:
    with school_site(pages=5) as fixture:
        resync = Resync(fixture)
        await resync.run()
        before = dict(resync.pages.pages)
        fixture.routes["/page-2"] = Response(b"busy", status=status)
        progress = await resync.run()

    assert resync.pages.pages[resync.url("/page-2")] == before[resync.url("/page-2")]
    assert progress.pages_failed == 1


@pytest.mark.anyio
async def test_a_site_that_is_busy_stays_ready_with_all_its_pages() -> None:
    with school_site(pages=5) as fixture:
        resync = Resync(fixture)
        await resync.run()
        fixture.routes["/"] = Response(b"<html><body><h1>Back soon</h1></body></html>")
        for n in range(1, 6):
            fixture.routes[f"/page-{n}"] = Response(b"busy", status=503)
        progress = await resync.run()

    assert progress.pages_indexed == 0
    assert resync.agents.statuses[resync.site.agent_id] == "ready"
    assert (await resync.pages.count_pages(resync.site.agent_id)).indexed == 5


@pytest.mark.anyio
async def test_a_robots_txt_that_fails_deletes_nothing() -> None:
    with school_site(pages=10) as fixture:
        resync = Resync(fixture)
        fixture.routes["/robots.txt"] = text(f"Sitemap: {resync.url('/all.xml')}\n")
        fixture.routes["/all.xml"] = sitemap([resync.url(f"/page-{n}") for n in range(1, 11)])
        resync.list_in_sitemap(["/page-1"])  # an old, shorter sitemap at the usual place
        await resync.run()
        assert len(resync.pages.pages) == 11

        fixture.routes["/robots.txt"] = Response(b"busy", status=503)
        progress = await resync.run()

    assert progress.pages_removed == 0
    assert len(resync.pages.pages) == 11


@pytest.mark.anyio
async def test_a_sitemap_that_was_cut_off_deletes_nothing() -> None:
    with school_site(pages=10) as fixture:
        resync = Resync(fixture)
        await resync.run()
        whole = fixture.routes["/sitemap.xml"]
        half = whole.body[: len(whole.body) // 2]
        fixture.routes["/sitemap.xml"] = Response(half, content_type=whole.content_type)
        progress = await resync.run()

    assert progress.pages_removed == 0
    assert len(resync.pages.pages) == 11
