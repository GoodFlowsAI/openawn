"""The entry point: a fetched HTML page -> CleanPage.

1. Remove boilerplate (menus, footers, cookie banners).
2. trafilatura extracts the main content as Markdown.
3. Use our own conversion instead when trafilatura kept too little: under 50 words,
   under a third of what our conversion keeps, or without the page's <h1>.
   Home pages need this: trafilatura drops a hero heading and card titles.
4. Under 50 words in the end: the page is skipped as "too little text".
"""

import hashlib
from dataclasses import dataclass

from bs4 import BeautifulSoup

from app.rag.cleaning.boilerplate import strip_boilerplate
from app.rag.cleaning.extract import extract_markdown
from app.rag.cleaning.fallback import clean_spaces, html_to_markdown
from app.rag.cleaning.words import count_words

MIN_WORDS = 50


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

    fallback = html_to_markdown(soup).strip()
    extracted = (extract_markdown(str(soup)) or "").strip()
    if trafilatura_kept_enough(extracted, fallback, main_heading(soup)):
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


def trafilatura_kept_enough(extracted: str, fallback: str, heading: str | None) -> bool:
    extracted_words = count_words(extracted)
    if extracted_words < MIN_WORDS:
        return False
    if extracted_words * 3 < count_words(fallback):
        return False
    if heading and heading not in clean_spaces(extracted):
        return False
    return True


def main_heading(soup: BeautifulSoup) -> str | None:
    """The text of the first <h1> left after boilerplate was removed."""
    h1 = soup.find("h1")
    text = clean_spaces(h1.get_text(" ")) if h1 else ""
    return text or None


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
