import pytest
from langchain_community.document_loaders.sitemap import SitemapLoader

from app.rag.loaders.sitemap import is_whole_xml, parse_sitemap, read_sitemaps
from tests.rag.fixture_site import Response, page, serve, sitemap, sitemap_index, xml
from tests.rag.loaders.helpers import fixture_fetcher

URLSET = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc> https://example.com/ </loc><lastmod>2026-11-02</lastmod></url>
  <url><loc>https://example.com/fees</loc><lastmod>2026-12-01T10:00:00+05:30</lastmod></url>
  <url><loc>https://example.com/contact</loc><lastmod>not a date</lastmod></url>
</urlset>"""


def test_parse_a_sitemap_with_dates() -> None:
    entries, nested = parse_sitemap(URLSET, "https://example.com/sitemap.xml")
    assert [entry.url for entry in entries] == [
        "https://example.com/",
        "https://example.com/fees",
        "https://example.com/contact",
    ]
    assert entries[0].lastmod is not None and entries[0].lastmod.day == 2
    assert entries[1].lastmod is not None and entries[1].lastmod.hour == 10
    assert entries[2].lastmod is None
    assert nested == []


def test_langchain_never_fetches_nested_sitemaps(monkeypatch: pytest.MonkeyPatch) -> None:
    def no_fetching(*args: object, **kwargs: object) -> None:
        raise AssertionError("LangChain tried to fetch a sitemap itself")

    monkeypatch.setattr(SitemapLoader, "scrape_all", no_fetching)
    index = sitemap_index(["http://169.254.169.254/a.xml", "https://example.com/b.xml"])
    entries, nested = parse_sitemap(index.body.decode(), "https://example.com/sitemap.xml")
    assert entries == []
    assert nested == ["http://169.254.169.254/a.xml", "https://example.com/b.xml"]


@pytest.mark.anyio
async def test_follows_the_sitemaps_robots_txt_lists_and_nested_indexes() -> None:
    with serve({}) as site:
        site.routes.update(
            {
                "/maps/main.xml": sitemap_index([f"{site.url}/maps/a.xml"]),
                "/maps/a.xml": sitemap_index([f"{site.url}/maps/b.xml"]),
                "/maps/b.xml": sitemap([f"{site.url}/fees", f"{site.url}/about"]),
            }
        )
        async with fixture_fetcher() as fetcher:
            result = await read_sitemaps(fetcher, site.url + "/", [f"{site.url}/maps/main.xml"])
    assert result.read
    assert result.complete
    assert [entry.url for entry in result.entries] == [f"{site.url}/fees", f"{site.url}/about"]


@pytest.mark.anyio
async def test_tries_sitemap_xml_then_sitemap_index_xml() -> None:
    with serve({}) as site:
        site.routes["/sitemap_index.xml"] = sitemap([f"{site.url}/fees"])
        async with fixture_fetcher() as fetcher:
            result = await read_sitemaps(fetcher, site.url + "/", [])
        assert site.requests == ["/sitemap.xml", "/sitemap_index.xml"]
    assert [entry.url for entry in result.entries] == [f"{site.url}/fees"]
    assert result.complete  # a missing sitemap.xml doesn't count: it's an alternative


@pytest.mark.anyio
async def test_a_nested_sitemap_that_fails_makes_the_result_incomplete() -> None:
    with serve({}) as site:
        site.routes["/sitemap.xml"] = sitemap_index(
            [f"{site.url}/pages.xml", f"{site.url}/posts.xml"]
        )
        site.routes["/pages.xml"] = sitemap([f"{site.url}/fees"])
        site.routes["/posts.xml"] = Response(b"busy", status=503)
        async with fixture_fetcher() as fetcher:
            result = await read_sitemaps(fetcher, site.url + "/", [])
    assert result.read
    assert not result.complete
    assert [entry.url for entry in result.entries] == [f"{site.url}/fees"]


@pytest.mark.anyio
async def test_a_listed_sitemap_that_fails_makes_the_result_incomplete() -> None:
    with serve({}) as site:
        site.routes["/a.xml"] = sitemap([f"{site.url}/fees"])
        async with fixture_fetcher() as fetcher:
            listed = [f"{site.url}/a.xml", f"{site.url}/missing.xml"]
            result = await read_sitemaps(fetcher, site.url + "/", listed)
    assert result.read
    assert not result.complete


@pytest.mark.anyio
async def test_stops_at_the_first_usual_place_that_works() -> None:
    with serve({}) as site:
        site.routes["/sitemap.xml"] = sitemap([f"{site.url}/fees"])
        async with fixture_fetcher() as fetcher:
            await read_sitemaps(fetcher, site.url + "/", [])
        assert site.requests == ["/sitemap.xml"]


@pytest.mark.anyio
async def test_an_html_page_at_sitemap_xml_is_not_a_sitemap() -> None:
    with serve({"/sitemap.xml": page("Home"), "/sitemap_index.xml": xml("<nothing/>")}) as site:
        async with fixture_fetcher() as fetcher:
            result = await read_sitemaps(fetcher, site.url + "/", [])
    assert not result.read
    assert not result.complete
    assert result.entries == []


@pytest.mark.anyio
async def test_a_sitemap_that_points_to_itself_is_read_once() -> None:
    with serve({}) as site:
        site.routes["/sitemap.xml"] = sitemap_index([f"{site.url}/sitemap.xml"])
        async with fixture_fetcher() as fetcher:
            await read_sitemaps(fetcher, site.url + "/", [])
        assert site.requests.count("/sitemap.xml") == 1


@pytest.mark.anyio
async def test_a_usual_place_that_fails_for_now_makes_the_result_incomplete() -> None:
    with serve({"/sitemap.xml": Response(b"busy", status=503)}) as site:
        site.routes["/sitemap_index.xml"] = sitemap([f"{site.url}/fees"])
        async with fixture_fetcher() as fetcher:
            sitemaps = await read_sitemaps(fetcher, site.url, [])
    assert sitemaps.read
    assert not sitemaps.complete


@pytest.mark.parametrize(
    ("xml", "whole"),
    [
        ('<?xml version="1.0" encoding="UTF-16"?>\n<urlset><url/></urlset>', True),
        ("\ufeff\n<urlset></urlset>\n", True),
        ("<urlset><url><loc>https://example.com/fees</loc>", False),
        ("", False),
    ],
)
def test_a_cut_off_file_is_noticed(xml: str, whole: bool) -> None:
    assert is_whole_xml(xml) is whole
