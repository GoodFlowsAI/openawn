"""The entry point: a fetched HTML page -> CleanPage.

1. Remove boilerplate (menus, footers, cookie banners).
2. trafilatura extracts the main content as Markdown.
3. Use our own conversion instead when trafilatura kept too little: under 50 words, under
   nine tenths of the page's words, or without one of its headings, phone numbers or email
   addresses (kept_enough.py). Home pages and FAQs often need this.
4. Under 50 words in the end: the page is skipped as "too little text".
"""

import hashlib
from dataclasses import dataclass

from bs4 import BeautifulSoup

from app.rag.cleaning.boilerplate import strip_boilerplate
from app.rag.cleaning.extract import extract_markdown
from app.rag.cleaning.fallback import clean_spaces, html_to_markdown
from app.rag.cleaning.kept_enough import MIN_WORDS, kept_enough
from app.rag.cleaning.words import count_words


@dataclass(frozen=True)
class CleanPage:
    title: str | None
    text: str  # Markdown with # headings
    word_count: int
    content_hash: str  # SHA-256 of text; the same hash on re-sync means nothing changed
    too_little_text: bool  # under MIN_WORDS: skip the page
    method: str  # "trafilatura" or "fallback", to explain odd results


def clean_page(html: str) -> CleanPage:
    soup = BeautifulSoup(html, "lxml")
    title = page_title(soup)
    strip_boilerplate(soup)

    extracted = (extract_markdown(str(soup)) or "").strip()
    fallback = html_to_markdown(soup)
    if kept_enough(extracted, fallback):
        text, method = extracted, "trafilatura"
    else:
        text, method = fallback, "fallback"

    words = count_words(text)
    return CleanPage(
        title=title,
        text=text,
        word_count=words,
        content_hash=hashlib.sha256(text.encode("utf-8")).hexdigest(),
        too_little_text=words < MIN_WORDS,
        method=method,
    )


def page_title(soup: BeautifulSoup) -> str | None:
    """<title>, else og:title, else the first <h1>."""
    if soup.title and soup.title.get_text(strip=True):
        return clean_spaces(soup.title.get_text())
    og = soup.find("meta", attrs={"property": "og:title"})
    if og and og.get("content"):
        return clean_spaces(str(og["content"]))
    h1 = soup.find("h1")
    if h1 and h1.get_text(strip=True):
        return clean_spaces(h1.get_text(" "))
    return None
