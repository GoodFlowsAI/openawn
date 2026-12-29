"""A fetched page -> what to save: cleaned text and chunks (not yet embedded).

Pages are skipped when they have too little text, or the same text as a page
already read in this import (for example / and /index.html). A page with the same
text as at the last import is kept as it is, so it costs no new embedding.

A page that can't be fetched during a re-sync keeps the copy we saved before: a site
that is busy for a minute must not lose its answers. Only a page the site says is gone
(404 or 410) loses its text.
"""

from dataclasses import dataclass, replace
from datetime import datetime

from app.features.crawl.domain.page import (
    FAILED,
    INDEXED,
    SKIPPED,
    TOO_LITTLE_TEXT,
    PageToSave,
)
from app.rag.chunking.chunk import Chunk
from app.rag.chunking.split import split_into_chunks
from app.rag.cleaning.clean_page import clean_page
from app.rag.loaders.fetch import FetchResult

GONE = {404, 410}


@dataclass(frozen=True)
class ReadPage:
    page: PageToSave  # chunks still empty
    chunks: list[Chunk]  # to embed; empty unless the page is new or changed


def read_page(
    result: FetchResult,
    lastmod: datetime | None,
    saved_hashes: dict[str, str],
    seen_hashes: dict[str, str],
) -> ReadPage:
    """seen_hashes (hash -> url) is filled in as pages are read, in order."""
    url = result.url
    if result.status != "ok" or result.text is None:
        page = PageToSave(
            url, result.status, result.reason, result.http_status, sitemap_lastmod=lastmod
        )
        if result.status == FAILED and result.http_status not in GONE and url in saved_hashes:
            seen_hashes.setdefault(saved_hashes[url], url)  # its text is still in use
            page = replace(page, keep_saved=True)
        return ReadPage(page, [])

    clean = clean_page(result.text)
    if clean.content_hash in seen_hashes:
        reason = f"same text as {seen_hashes[clean.content_hash]}"
        page = PageToSave(url, SKIPPED, reason, result.http_status, clean.title)
        return ReadPage(page, [])
    seen_hashes[clean.content_hash] = url

    page = PageToSave(
        url,
        INDEXED,
        http_status=result.http_status,
        title=clean.title,
        content=clean.text,
        content_hash=clean.content_hash,
        sitemap_lastmod=lastmod,
    )
    chunks = [] if clean.too_little_text else split_into_chunks(clean.text)
    if not chunks:
        return ReadPage(replace(page, status=SKIPPED, reason=TOO_LITTLE_TEXT), [])
    if saved_hashes.get(url) == clean.content_hash:
        return ReadPage(replace(page, unchanged=True), [])
    return ReadPage(page, chunks)
