"""Read a site's sitemaps: the list of its pages, with their last-modified dates.

LangChain's SitemapLoader parses each sitemap file. We don't let it fetch anything:
its parse_sitemap() fetches nested sitemaps itself, with no address check. So we take
the nested <sitemap> entries out first and fetch them through our own Fetcher.
This is the only loader file that imports LangChain.
"""

from collections import deque
from dataclasses import dataclass
from datetime import datetime

from bs4 import BeautifulSoup
from langchain_community.document_loaders.sitemap import SitemapLoader

from app.rag.loaders.fetch import Fetcher
from app.rag.loaders.site import home_url

# A sitemap index can point to more indexes; LangChain stops at 10 levels too.
MAX_DEPTH = 10
# Enough for any site we import (200 pages); stops a sitemap that lists thousands of files.
MAX_SITEMAP_FILES = 50
# Where we look when robots.txt names no sitemap, in this order.
USUAL_PLACES = ("sitemap.xml", "sitemap_index.xml")


@dataclass(frozen=True)
class SitemapEntry:
    url: str
    lastmod: datetime | None


@dataclass(frozen=True)
class Sitemaps:
    entries: list[SitemapEntry]
    read: bool  # True when at least one sitemap file was fetched and parsed


def parse_sitemap(xml: str, sitemap_url: str) -> tuple[list[SitemapEntry], list[str]]:
    """One sitemap file -> (its page entries, the nested sitemap URLs it points to)."""
    soup = BeautifulSoup(xml, "xml")
    nested = []
    for sitemap in soup.find_all("sitemap"):
        loc = sitemap.find("loc")
        if loc and loc.text.strip():
            nested.append(loc.text.strip())
        sitemap.decompose()  # so LangChain doesn't fetch it

    # restrict_to_same_domain=False: we check the site ourselves, and treat www. and the
    # bare domain as one site, which LangChain doesn't.
    loader = SitemapLoader(sitemap_url, restrict_to_same_domain=False)
    rows = loader.parse_sitemap(soup)
    entries = [SitemapEntry(row["loc"], parse_date(row.get("lastmod"))) for row in rows]
    return [entry for entry in entries if entry.url], nested


def parse_date(text: str | None) -> datetime | None:
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.strip())
    except ValueError:
        return None


async def read_sitemaps(fetcher: Fetcher, site_url: str, listed: list[str]) -> Sitemaps:
    """Read the sitemaps robots.txt listed, or the usual places when it listed none.

    Nested sitemap indexes are followed. A file that can't be fetched or holds no
    entries is passed over.
    """
    if listed:
        starts = listed
    else:
        starts = [home_url(site_url) + place for place in USUAL_PLACES]

    entries: list[SitemapEntry] = []
    read_any = False
    for start in starts:
        found, read = await read_one_tree(fetcher, site_url, start)
        entries.extend(found)
        read_any = read_any or read
        if read and not listed:
            break  # the usual places are alternatives: stop at the first that works
    return Sitemaps(entries, read_any)


async def read_one_tree(
    fetcher: Fetcher, site_url: str, start: str
) -> tuple[list[SitemapEntry], bool]:
    """A sitemap and every sitemap nested under it, breadth first."""
    entries: list[SitemapEntry] = []
    read = False
    queue = deque([(start, 0)])
    seen = {start}
    files = 0
    while queue and files < MAX_SITEMAP_FILES:
        url, depth = queue.popleft()
        files += 1
        result = await fetcher.fetch(url, site_url)
        if result.status != "ok" or not result.text:
            continue
        found, nested = parse_sitemap(result.text, url)
        if not found and not nested:
            continue  # not a sitemap, for example an HTML page served for every path
        read = True
        entries.extend(found)
        if depth + 1 < MAX_DEPTH:
            for child in nested:
                if child not in seen:
                    seen.add(child)
                    queue.append((child, depth + 1))
    return entries, read
