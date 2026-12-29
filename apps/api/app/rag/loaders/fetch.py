"""Fetch URLs safely: one at a time or many at once (8 at a time by default).

Every redirect hop is checked again (url_safety.py), and so is the address we connect to
(checked_connect.py), so a public page can't send us to a private address. One bad page
never stops a crawl: each URL gets its own FetchResult, "ok", "skipped" (not something we
import) or "failed" (with the reason shown to the owner).
"""

import asyncio
from dataclasses import dataclass

import httpx2
from bs4 import UnicodeDammit

from app.rag.loaders.site import clean_link, same_site
from app.rag.loaders.url_safety import UrlRefusedError, check_url_is_public

TIMEOUT_SECONDS = 15.0
MAX_BYTES = 5 * 1024 * 1024
MAX_REDIRECTS = 5
CONCURRENCY = 8
REDIRECT_STATUSES = {301, 302, 303, 307, 308}
WEB_PAGE_TYPES = ("text/html", "application/xhtml+xml")


@dataclass(frozen=True)
class FetchResult:
    url: str  # the URL we were asked to fetch
    final_url: str  # where it ended up after redirects
    status: str  # "ok", "skipped" or "failed"
    reason: str | None = None  # why skipped or failed, for example "http 404"
    http_status: int | None = None
    content_type: str | None = None
    text: str | None = None  # the decoded body, when status is "ok"

    @property
    def missing(self) -> bool:
        """The site answered that it has no such file. A timeout, a 429 ("too many requests")
        or a 503 tells us nothing: the file may be there next time."""
        status = self.http_status or 0
        return 400 <= status < 500 and status != 429


class Fetcher:
    """Fetches for one crawl. Holds the HTTP client and the limits."""

    def __init__(
        self,
        client: httpx2.AsyncClient,
        trusted_hosts: frozenset[str] = frozenset(),
        timeout_seconds: float = TIMEOUT_SECONDS,
        max_bytes: int = MAX_BYTES,
        concurrency: int = CONCURRENCY,
    ) -> None:
        self.client = client
        self.trusted_hosts = trusted_hosts  # tests only; see url_safety.py
        self.timeout_seconds = timeout_seconds
        self.max_bytes = max_bytes
        self.limit = asyncio.Semaphore(concurrency)

    async def fetch_page(self, url: str, site_url: str | None) -> FetchResult:
        """Fetch a web page. Anything that isn't HTML is skipped as "not a web page"."""
        return await self.fetch(url, site_url, accept=WEB_PAGE_TYPES)

    async def fetch_pages(self, urls: list[str], site_url: str) -> list[FetchResult]:
        """Fetch many pages at once, never more than `concurrency` at a time. Same order as urls."""
        return list(await asyncio.gather(*(self.fetch_page(url, site_url) for url in urls)))

    async def fetch(
        self, url: str, site_url: str | None, accept: tuple[str, ...] | None = None
    ) -> FetchResult:
        """Fetch one URL.

        site_url: redirects that leave this site are skipped. None follows any public redirect
        (used for the first request to a site, which may redirect to its real address).
        accept: content types we want; None accepts any.
        """
        async with self.limit:
            try:
                async with asyncio.timeout(self.timeout_seconds):
                    return await self.follow_redirects(url, site_url, accept)
            except (TimeoutError, httpx2.TimeoutException):
                return FetchResult(url, url, "failed", "timeout")
            except UrlRefusedError as error:
                return FetchResult(url, url, "failed", f"refused: {error}")
            except httpx2.HTTPError as error:
                reason = f"could not connect ({type(error).__name__})"
                return FetchResult(url, url, "failed", reason)

    async def follow_redirects(
        self, url: str, site_url: str | None, accept: tuple[str, ...] | None
    ) -> FetchResult:
        current = url
        for _ in range(MAX_REDIRECTS + 1):
            try:
                await check_url_is_public(current, self.trusted_hosts)
            except UrlRefusedError as error:
                return FetchResult(url, current, "failed", f"refused: {error}")
            if site_url is not None and not same_site(current, site_url):
                return FetchResult(url, current, "skipped", "redirects to another site")

            async with self.client.stream("GET", current) as response:
                location = response.headers.get("location")
                if response.status_code in REDIRECT_STATUSES and location:
                    target = clean_link(location, current)
                    if target is None:
                        return FetchResult(url, current, "failed", "redirects to a bad address")
                    current = target
                    continue
                return await self.read_response(url, current, response, accept)
        return FetchResult(url, current, "failed", "too many redirects")

    async def read_response(
        self,
        url: str,
        final_url: str,
        response: httpx2.Response,
        accept: tuple[str, ...] | None,
    ) -> FetchResult:
        status = response.status_code
        content_type = media_type(response.headers.get("content-type", ""))
        if status >= 400:
            return FetchResult(url, final_url, "failed", f"http {status}", status, content_type)
        if accept is not None and content_type not in accept:
            return FetchResult(url, final_url, "skipped", "not a web page", status, content_type)

        body = bytearray()
        async for piece in response.aiter_bytes():
            body.extend(piece)
            if len(body) > self.max_bytes:
                reason = f"too large (over {self.max_bytes // (1024 * 1024)} MB)"
                return FetchResult(url, final_url, "failed", reason, status, content_type)
        text = decode(bytes(body), charset(response.headers.get("content-type", "")))
        return FetchResult(url, final_url, "ok", None, status, content_type, text)


def media_type(content_type: str) -> str:
    """'text/html; charset=utf-8' -> 'text/html'"""
    return content_type.split(";")[0].strip().lower()


def charset(content_type: str) -> str | None:
    for part in content_type.split(";")[1:]:
        name, _, value = part.strip().partition("=")
        if name.lower() == "charset" and value:
            return value.strip("\"'")
    return None


def decode(body: bytes, declared_charset: str | None) -> str:
    """Bytes to text: the header's charset, else the page's own <meta charset>, else a guess."""
    guesses = [declared_charset] if declared_charset else []
    return UnicodeDammit(body, guesses, is_html=True).unicode_markup or ""
