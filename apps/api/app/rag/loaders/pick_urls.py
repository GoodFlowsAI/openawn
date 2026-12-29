"""Choose which pages to import: up to 200, home page first, then shorter paths.

Shorter paths first because /fees usually matters more to visitors than
/blog/2019/05/old-news. URLs on other sites are dropped. Links to files we don't
import (PDF, images, archives) and pages robots.txt blocks are kept as "skipped",
so the owner sees why they are missing.
"""

from dataclasses import dataclass
from pathlib import PurePosixPath
from urllib.parse import urlsplit

from app.rag.loaders.robots import Robots
from app.rag.loaders.site import clean_link, normalise_url, same_site

MAX_PAGES = 200

NOT_WEB_PAGES = {
    # documents
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".csv", ".txt", ".rtf", ".odt",
    # images
    ".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".ico", ".bmp", ".avif", ".heic",
    # audio and video
    ".mp3", ".mp4", ".mov", ".avi", ".webm", ".wav",
    # archives and programs
    ".zip", ".gz", ".rar", ".7z", ".tar", ".exe", ".dmg", ".apk",
    # data and code
    ".xml", ".json", ".css", ".js",
}  # fmt: skip


@dataclass(frozen=True)
class SkippedUrl:
    url: str
    reason: str  # "not a web page" or "blocked by robots.txt"


@dataclass(frozen=True)
class PickedUrls:
    pages: list[str]  # to fetch, home page first, at most MAX_PAGES
    skipped: list[SkippedUrl]  # at most MAX_PAGES, so a shop's 5,000 PDFs don't flood the list
    found: int  # same-site URLs found, before the cap ("184 of 950 pages")


def pick_urls(
    candidates: list[str],
    home: str,
    site_url: str,
    robots: Robots,
    limit: int = MAX_PAGES,
) -> PickedUrls:
    home = normalise_url(home)
    unique: list[str] = []
    seen: set[str] = set()
    for candidate in [home, *candidates]:
        url = clean_link(candidate)
        if url is None:
            continue
        is_web_url = urlsplit(url).scheme in ("http", "https")
        if url not in seen and is_web_url and same_site(url, site_url):
            seen.add(url)
            unique.append(url)

    pages: list[str] = []
    skipped: list[SkippedUrl] = []
    for url in unique:
        if not looks_like_a_web_page(url):
            skipped.append(SkippedUrl(url, "not a web page"))
        elif not robots.allows(url):
            skipped.append(SkippedUrl(url, "blocked by robots.txt"))
        else:
            pages.append(url)

    pages.sort(key=lambda url: (url != home, path_depth(url), len(url), url))
    return PickedUrls(pages=pages[:limit], skipped=skipped[:limit], found=len(unique))


def looks_like_a_web_page(url: str) -> bool:
    suffix = PurePosixPath(urlsplit(url).path).suffix.lower()
    return suffix not in NOT_WEB_PAGES


def path_depth(url: str) -> int:
    """/ -> 0, /fees -> 1, /admissions/fees -> 2"""
    return len([part for part in urlsplit(url).path.split("/") if part])
