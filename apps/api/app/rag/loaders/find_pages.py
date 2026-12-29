"""The entry point for an import: a site's URL -> the pages to fetch.

1. Fetch the home page. It may redirect (http -> https, example.com -> www.example.com,
   or to another domain); where it lands is the site from then on.
2. Read robots.txt: its rules and the sitemaps it lists.
3. Read the sitemaps. No sitemap: use the links on the home page instead.
4. Pick up to 200 pages, home page first.

The home page comes back already fetched, so the import can save it first and
turn on "Start chatting" while the rest loads.
"""

from dataclasses import dataclass
from datetime import datetime

from app.rag.loaders.fetch import Fetcher, FetchResult
from app.rag.loaders.home_links import same_site_links
from app.rag.loaders.pick_urls import SkippedUrl, pick_urls
from app.rag.loaders.robots import load_robots
from app.rag.loaders.site import clean_link, home_url, normalise_url
from app.rag.loaders.sitemap import read_sitemaps
from app.rag.loaders.url_safety import check_url_is_public


class SiteUnreachableError(Exception):
    """The home page couldn't be loaded, so there is nothing to import. The message says why."""


@dataclass(frozen=True)
class SitePages:
    site_url: str  # the home page after redirects, for example https://www.example.com/
    home: FetchResult  # already fetched; status "ok"
    page_urls: list[str]  # to fetch, home page first, at most 200
    skipped: list[SkippedUrl]  # not web pages, or blocked by robots.txt
    found: int  # same-site URLs found before the 200 cap
    lastmod: dict[str, datetime]  # from the sitemap, where it gives one
    sitemap_read: bool  # False: the pages came from the home page's links instead
    sitemap_complete: bool  # robots.txt and every sitemap were read; see Sitemaps.complete


async def find_pages(fetcher: Fetcher, url: str) -> SitePages:
    """Raises UrlRefusedError (url_safety.py) for a URL we won't fetch, and
    SiteUnreachableError when the home page can't be loaded."""
    await check_url_is_public(url, fetcher.trusted_hosts)
    home = await fetcher.fetch_page(home_url(url), site_url=None)
    if home.status != "ok" or home.text is None:
        raise SiteUnreachableError(f"The home page could not be loaded: {home.reason}")
    site_url = home_url(home.final_url)

    robots = await load_robots(fetcher, site_url)
    sitemaps = await read_sitemaps(fetcher, site_url, robots.sitemaps)
    if sitemaps.read:
        candidates = [entry.url for entry in sitemaps.entries]
    else:
        candidates = same_site_links(home.text, home.final_url, site_url)

    picked = pick_urls(candidates, normalise_url(home.final_url), site_url, robots)
    lastmod = {
        url: entry.lastmod
        for entry in sitemaps.entries
        if entry.lastmod and (url := clean_link(entry.url))
    }
    return SitePages(
        site_url=site_url,
        home=home,
        page_urls=picked.pages,
        skipped=picked.skipped,
        found=picked.found,
        lastmod=lastmod,
        sitemap_read=sitemaps.read,
        sitemap_complete=sitemaps.complete and robots.read,
    )
