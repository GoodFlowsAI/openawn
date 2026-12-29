"""The import use case on a fixture website, with fake repos and the fake embedder."""

import time
import uuid

import pytest

from app.features.crawl.domain.agent_site import AgentSite
from app.features.crawl.usecases.import_site import import_site
from app.rag.embeddings.fake import FakeEmbedder
from app.rag.loaders.find_pages import SiteUnreachableError
from tests.features.crawl.fakes import Events, FakeAgents, FakePageRepo
from tests.features.crawl.school_site import school_site
from tests.rag.fixture_site import Response, serve
from tests.rag.loaders.helpers import fixture_fetcher


async def run_import(site_url: str, events: Events, pages: FakePageRepo, embedder: FakeEmbedder):
    site = AgentSite(uuid.uuid4(), site_url + "/", 200, "fake/1024")
    agents = FakeAgents(events)
    async with fixture_fetcher() as fetcher:
        progress = await import_site(site, agents, pages, fetcher, embedder, events.report)
    return site, agents, progress


@pytest.mark.anyio
async def test_a_200_page_site_imports_fully() -> None:
    events, embedder = Events(), FakeEmbedder()
    pages = FakePageRepo(events)
    with school_site(pages=199) as fixture:
        site, agents, progress = await run_import(fixture.url, events, pages, embedder)

    assert (progress.pages_total, progress.pages_done, progress.pages_indexed) == (200, 200, 200)
    assert progress.stage == "done"
    assert events.log[-1] == ("progress", progress.as_dict())
    assert len(pages.pages) == 200
    assert all(page.chunks for page in pages.pages.values())
    assert agents.statuses[site.agent_id] == "ready"
    assert agents.names[site.agent_id] == "Green Valley School"
    chunk_count = sum(len(page.chunks) for page in pages.pages.values())
    assert embedder.texts_embedded == chunk_count
    assert len(embedder.document_calls) == 1 + 8  # home page, then 199 pages in batches of 25


@pytest.mark.anyio
async def test_the_home_page_and_name_come_before_any_other_page() -> None:
    events = Events()
    pages = FakePageRepo(events)
    with school_site(pages=30) as fixture:
        await run_import(fixture.url, events, pages, FakeEmbedder())

    home = fixture.url + "/"
    first_page = events.index_of("page")
    second_page = events.index_of("page", lambda url: url != home)
    assert events.log[first_page] == ("page", home)
    home_done = events.index_of("progress", lambda p: p["home_page_done"])
    assert first_page < events.index_of("name") < home_done < second_page


@pytest.mark.anyio
async def test_skipped_and_failed_pages_are_recorded_and_the_import_goes_on() -> None:
    events = Events()
    pages = FakePageRepo(events)
    with school_site(pages=10, awkward=True) as fixture:
        site, agents, progress = await run_import(fixture.url, events, pages, FakeEmbedder())
        url = fixture.url

    awkward = ["/prospectus.pdf", "/private/staff", "/gone", "/tiny", "/copy-of-page-1"]
    outcome = {path: (pages.pages[url + path].status, pages.pages[url + path].reason)
               for path in awkward}  # fmt: skip
    assert outcome == {
        "/prospectus.pdf": ("skipped", "not a web page"),
        "/private/staff": ("skipped", "blocked by robots.txt"),
        "/gone": ("failed", "http 404"),
        "/tiny": ("skipped", "too little text"),
        "/copy-of-page-1": ("skipped", f"same text as {url}/page-1"),
    }
    assert pages.pages[url + "/gone"].http_status == 404
    assert progress.pages_indexed == 11  # home and 10 pages
    assert (progress.pages_failed, progress.pages_skipped, progress.urls_skipped) == (1, 2, 2)
    assert agents.statuses[site.agent_id] == "ready"


@pytest.mark.anyio
async def test_running_the_same_import_twice_gives_the_same_pages_and_embeds_nothing_new() -> None:
    events, embedder = Events(), FakeEmbedder()
    pages = FakePageRepo(events)
    with school_site(pages=40, awkward=True) as fixture:
        await run_import(fixture.url, events, pages, embedder)
        first = dict(pages.pages)
        embedded = embedder.texts_embedded
        _, _, again = await run_import(fixture.url, events, pages, embedder)

    assert pages.pages.keys() == first.keys()
    assert all(pages.pages[url].chunks == first[url].chunks for url in first)
    assert embedder.texts_embedded == embedded  # every page unchanged: no new vectors
    assert again.pages_indexed == 41


@pytest.mark.anyio
async def test_the_agent_fails_when_no_page_has_enough_text() -> None:
    events = Events()
    pages = FakePageRepo(events)
    tiny = Response(b"<html><head><title>Hi</title></head><body><p>Hello.</p></body></html>")
    with serve({"/": tiny}) as fixture:
        site, agents, progress = await run_import(fixture.url, events, pages, FakeEmbedder())
    assert progress.pages_indexed == 0
    assert agents.statuses[site.agent_id] == "failed"
    assert agents.names[site.agent_id] == "Hi"


@pytest.mark.anyio
async def test_an_unreachable_home_page_raises_for_the_worker_to_retry() -> None:
    events = Events()
    with serve({"/": Response(b"down", status=503)}) as fixture:
        with pytest.raises(SiteUnreachableError):
            await run_import(fixture.url, events, FakePageRepo(events), FakeEmbedder())


@pytest.mark.anyio
async def test_200_slow_pages_finish_in_under_30_seconds() -> None:
    events = Events()
    pages = FakePageRepo(events)
    with school_site(pages=199, delay=0.2) as fixture:
        started = time.monotonic()
        _, _, progress = await run_import(fixture.url, events, pages, FakeEmbedder())
        seconds = time.monotonic() - started
    assert progress.pages_indexed == 200
    assert seconds < 30, f"took {seconds:.1f} s"
