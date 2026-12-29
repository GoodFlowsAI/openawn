import pytest

from tests.rag.fixture_site import Response, page, redirect, serve
from tests.rag.loaders.helpers import fixture_fetcher

pytestmark = pytest.mark.anyio


async def test_fetches_a_page_and_decodes_it() -> None:
    with serve({"/": page("മലയാളം ഫീസ്", lang="ml")}) as site:
        async with fixture_fetcher() as fetcher:
            result = await fetcher.fetch_page(site.url + "/", site.url)
    assert result.status == "ok"
    assert result.http_status == 200
    assert result.content_type == "text/html"
    assert result.text is not None and "മലയാളം ഫീസ്" in result.text


async def test_reads_the_charset_from_the_page_when_the_header_has_none() -> None:
    html = '<html><head><meta charset="windows-1256"></head><body>رسوم</body></html>'
    body = Response(html.encode("windows-1256"), content_type="text/html")
    with serve({"/ar": body}) as site:
        async with fixture_fetcher() as fetcher:
            result = await fetcher.fetch_page(site.url + "/ar", site.url)
    assert result.text is not None and "رسوم" in result.text


async def test_an_error_page_fails_with_its_status() -> None:
    with serve({}) as site:
        async with fixture_fetcher() as fetcher:
            result = await fetcher.fetch_page(site.url + "/missing", site.url)
    assert (result.status, result.reason, result.http_status) == ("failed", "http 404", 404)


async def test_a_pdf_is_skipped_as_not_a_web_page() -> None:
    pdf = Response(b"%PDF-1.7", content_type="application/pdf")
    with serve({"/brochure": pdf}) as site:
        async with fixture_fetcher() as fetcher:
            result = await fetcher.fetch_page(site.url + "/brochure", site.url)
    assert (result.status, result.reason) == ("skipped", "not a web page")
    assert result.text is None


async def test_a_slow_page_fails_with_timeout() -> None:
    slow = page("Slow")
    slow.delay = 2.0
    with serve({"/slow": slow}) as site:
        async with fixture_fetcher(timeout_seconds=0.3) as fetcher:
            result = await fetcher.fetch_page(site.url + "/slow", site.url)
    assert (result.status, result.reason) == ("failed", "timeout")


async def test_a_page_over_the_size_cap_fails() -> None:
    big = Response(b"<html><body>" + b"a" * 5000 + b"</body></html>")
    with serve({"/big": big}) as site:
        async with fixture_fetcher(max_bytes=1000) as fetcher:
            result = await fetcher.fetch_page(site.url + "/big", site.url)
    assert result.status == "failed"
    assert result.reason is not None and result.reason.startswith("too large")


async def test_follows_a_redirect_on_the_same_site() -> None:
    with serve({"/old": redirect("/new"), "/new": page("New")}) as site:
        async with fixture_fetcher() as fetcher:
            result = await fetcher.fetch_page(site.url + "/old", site.url)
    assert result.status == "ok"
    assert result.final_url == site.url + "/new"


async def test_a_redirect_to_another_site_is_skipped() -> None:
    with serve({"/out": redirect("https://8.8.8.8/")}) as site:
        async with fixture_fetcher() as fetcher:
            result = await fetcher.fetch_page(site.url + "/out", site.url)
    assert (result.status, result.reason) == ("skipped", "redirects to another site")


async def test_a_redirect_to_a_private_address_is_refused() -> None:
    target = "http://169.254.169.254/latest/meta-data/"
    with serve({"/trap": redirect(target)}) as site:
        async with fixture_fetcher() as fetcher:
            # site_url=None: even a fetch allowed to leave the site checks every hop
            result = await fetcher.fetch(site.url + "/trap", site_url=None)
    assert result.status == "failed"
    assert result.reason == "refused: 169.254.169.254 points to a private network address"
    assert result.final_url == target


async def test_a_redirect_loop_stops() -> None:
    with serve({"/a": redirect("/b"), "/b": redirect("/a")}) as site:
        async with fixture_fetcher() as fetcher:
            result = await fetcher.fetch_page(site.url + "/a", site.url)
    assert (result.status, result.reason) == ("failed", "too many redirects")


async def test_sends_an_honest_user_agent_and_no_language_or_referer() -> None:
    with serve({"/": page("Home")}) as site:
        async with fixture_fetcher() as fetcher:
            await fetcher.fetch_page(site.url + "/", site.url)
        headers = {name.lower(): value for name, value in site.headers[0].items()}
    assert headers["user-agent"].startswith("OpenAwnBot/")
    assert "accept-language" not in headers
    assert "referer" not in headers


async def test_never_more_than_8_requests_at_a_time_and_results_keep_their_order() -> None:
    routes = {}
    for n in range(24):
        response = page(f"Page {n}")
        response.delay = 0.15
        routes[f"/p{n}"] = response
    with serve(routes) as site:
        urls = [f"{site.url}/p{n}" for n in range(24)]
        async with fixture_fetcher() as fetcher:
            results = await fetcher.fetch_pages(urls, site.url)
        most_at_once = site.most_at_once
    assert 2 <= most_at_once <= 8
    assert [result.url for result in results] == urls
    assert all(result.status == "ok" for result in results)


async def test_a_redirect_to_a_malformed_address_fails_only_that_page() -> None:
    with serve({"/old": redirect("http://[your-site]/x"), "/fees": page("Fees")}) as site:
        async with fixture_fetcher() as fetcher:
            urls = [f"{site.url}/old", f"{site.url}/fees"]
            old, fees = await fetcher.fetch_pages(urls, site.url)
    assert (old.status, old.reason) == ("failed", "redirects to a bad address")
    assert fees.status == "ok"
