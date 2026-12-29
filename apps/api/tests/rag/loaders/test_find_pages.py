import pytest

from app.rag.loaders.find_pages import SiteUnreachableError, find_pages
from app.rag.loaders.url_safety import UrlRefusedError
from tests.rag.fixture_site import page, redirect, serve, sitemap, text, xml
from tests.rag.loaders.helpers import fixture_fetcher

pytestmark = pytest.mark.anyio


async def test_reads_the_sitemap_robots_txt_lists() -> None:
    with serve({"/": page("Home")}) as site:
        site.routes["/robots.txt"] = text(f"User-agent: *\nSitemap: {site.url}/maps/main.xml\n")
        site.routes["/maps/main.xml"] = xml(
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            f"<url><loc>{site.url}/about/team</loc><lastmod>2026-12-01</lastmod></url>"
            f"<url><loc>{site.url}/fees</loc></url>"
            "</urlset>"
        )
        async with fixture_fetcher() as fetcher:
            found = await find_pages(fetcher, site.url)
        home = site.url + "/"
    assert found.site_url == home
    assert found.home.status == "ok"
    assert found.page_urls == [home, f"{site.url}/fees", f"{site.url}/about/team"]
    assert found.sitemap_read
    assert found.sitemap_complete
    assert found.lastmod[f"{site.url}/about/team"].month == 12


async def test_200_pages_at_most_home_page_first() -> None:
    with serve({"/": page("Home")}) as site:
        urls = [f"{site.url}/"] + [f"{site.url}/page-{n}" for n in range(499)]
        site.routes["/sitemap.xml"] = sitemap(urls)
        async with fixture_fetcher() as fetcher:
            found = await find_pages(fetcher, site.url)
    assert len(found.page_urls) == 200
    assert found.page_urls[0] == f"{site.url}/"
    assert found.found == 500


async def test_no_sitemap_uses_the_links_on_the_home_page() -> None:
    links = (
        '<a href="/about">About</a> <a href="fees">Fees</a> <a href="/about#team">Team</a>'
        '<a href="https://other.com/x">Out</a> <a href="mailto:a@b.c">Mail</a>'
    )
    with serve({"/": page("Home", links)}) as site:
        async with fixture_fetcher() as fetcher:
            found = await find_pages(fetcher, site.url)
    assert found.page_urls == [f"{site.url}/", f"{site.url}/fees", f"{site.url}/about"]
    assert not found.sitemap_read
    assert not found.sitemap_complete


async def test_pages_blocked_by_robots_txt_are_listed_as_skipped() -> None:
    with serve({"/": page("Home")}) as site:
        site.routes["/robots.txt"] = text("User-agent: OpenAwnBot\nDisallow: /private\n")
        site.routes["/sitemap.xml"] = sitemap([f"{site.url}/private/a", f"{site.url}/open"])
        async with fixture_fetcher() as fetcher:
            found = await find_pages(fetcher, site.url)
    assert found.page_urls == [f"{site.url}/", f"{site.url}/open"]
    assert [(s.url, s.reason) for s in found.skipped] == [
        (f"{site.url}/private/a", "blocked by robots.txt")
    ]


async def test_the_site_is_where_the_home_page_lands() -> None:
    with serve({"/": redirect("/en/"), "/en/": page("Home")}) as site:
        async with fixture_fetcher() as fetcher:
            found = await find_pages(fetcher, site.url + "/admissions")
    assert found.home.final_url == f"{site.url}/en/"
    assert found.page_urls[0] == f"{site.url}/en/"


async def test_a_home_page_that_fails_stops_the_import() -> None:
    with serve({}) as site:
        async with fixture_fetcher() as fetcher:
            with pytest.raises(SiteUnreachableError, match="http 404"):
                await find_pages(fetcher, site.url)


async def test_a_private_address_is_refused_before_any_request() -> None:
    async with fixture_fetcher() as fetcher:
        with pytest.raises(UrlRefusedError):
            await find_pages(fetcher, "http://10.0.0.7/")


async def test_a_malformed_link_on_the_home_page_is_skipped() -> None:
    links = '<a href="http://[your-site]/x">Oops</a> <a href="/fees">Fees</a>'
    with serve({"/": page("Home", links)}) as site:
        async with fixture_fetcher() as fetcher:
            found = await find_pages(fetcher, site.url)
    assert found.page_urls == [f"{site.url}/", f"{site.url}/fees"]


async def test_a_malformed_address_in_the_sitemap_is_skipped() -> None:
    with serve({"/": page("Home")}) as site:
        site.routes["/sitemap.xml"] = xml(
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            "<url><loc>http://[your-site]/x</loc><lastmod>2026-12-01</lastmod></url>"
            f"<url><loc>{site.url}/fees</loc></url>"
            "</urlset>"
        )
        async with fixture_fetcher() as fetcher:
            found = await find_pages(fetcher, site.url)
    assert found.page_urls == [f"{site.url}/", f"{site.url}/fees"]
