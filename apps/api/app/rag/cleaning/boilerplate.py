"""Remove the parts of a page that repeat on every page and answer no question.

Menus, the site header and footer, sidebars, cookie and consent banners, scripts
and styles. Runs before both extract.py and fallback.py, so a cookie banner never
reaches a chunk.

Careful with what is inside <main> or <article>: a blog post's title sits in
<header class="entry-header">, and a bakery may sell "cookie" products. So header,
footer, aside and layout class names count only outside <main> and <article>, and
cookie banners are matched by banner names, not by the word "cookie" alone.
"""

import re

from bs4 import (
    BeautifulSoup,
    Comment,
    Declaration,
    Doctype,
    NavigableString,
    ProcessingInstruction,
    Tag,
)

# Never content, wherever they are.
NOISE_TAGS = ["script", "style", "noscript", "template", "iframe", "svg", "canvas", "form", "nav"]
# The site's own header, footer and sidebar: only outside <main> and <article>.
PAGE_LAYOUT_TAGS = ["header", "footer", "aside"]
# ARIA roles of menus, search boxes and pop-ups, wherever they are.
NOISE_ROLES = {"navigation", "search", "dialog", "alertdialog"}
# ARIA roles of the site's header, footer and sidebar: only outside <main> and <article>.
PAGE_LAYOUT_ROLES = {"banner", "contentinfo", "complementary"}
# Cookie and consent banners, wherever they are (id or class names).
BANNER_NAMES = re.compile(
    r"cookie[-_]?(banner|notice|consent|bar|popup|law|message|modal|alert|wall)"
    r"|cookieconsent|cookiebot|onetrust|gdpr|cc-window|cc-banner"
    r"|consent[-_]?(banner|bar|popup|modal|notice|manager)",
    re.IGNORECASE,
)
# Exact id or class names of menus and page layout built from plain divs.
PAGE_LAYOUT_NAMES = {
    "nav", "navbar", "navigation", "main-menu", "mega-menu", "breadcrumb",
    "breadcrumbs", "header", "site-header", "footer", "site-footer", "sidebar",
    "skip-link", "top-bar", "topbar",
}  # fmt: skip
# Often the site's menu, but on a restaurant's page it can be the food: only a menu when
# nearly all of its text is links.
MAYBE_MENU_NAMES = {"menu"}
KEEP = {"html", "body", "main", "article"}
# Markup that is never page text, though BeautifulSoup keeps it as strings: HTML
# comments (React's <!--$?--> markers, page builders' "Block section" notes),
# <!DOCTYPE> and <?xml ...?>.
NOT_TEXT = (Comment, Declaration, Doctype, ProcessingInstruction)


def strip_boilerplate(soup: BeautifulSoup) -> BeautifulSoup:
    """Removes the boilerplate in place and returns the same soup."""
    for node in soup.find_all(string=lambda text: isinstance(text, NOT_TEXT)):
        node.extract()
    for tag in soup.find_all(NOISE_TAGS):
        tag.decompose()
    for tag in soup.find_all(is_boilerplate):
        tag.decompose()
    remove_skip_links(soup)
    return soup


def remove_skip_links(soup: BeautifulSoup) -> None:
    """Links to a place on the same page, before any other text: "Skip to content" in any
    language, or the menu of a one-page site. Further down they can be a FAQ's questions."""
    for text in soup.body.find_all(string=True) if soup.body else []:
        if type(text) is not NavigableString or not text.strip():
            continue
        link = text.find_parent("a")
        if link is None or not str(link.get("href") or "").startswith("#"):
            return
        text.extract()


def is_boilerplate(tag: Tag) -> bool:
    if tag.name in KEEP:
        return False
    names = [str(tag.get("id") or ""), *as_list(tag.get("class"))]
    role = tag.get("role")
    if role in NOISE_ROLES or tag.get("aria-modal") == "true":
        return True
    if any(BANNER_NAMES.search(name) for name in names):
        return True
    if tag.find_parent(["main", "article"]):
        return False
    if tag.name in PAGE_LAYOUT_TAGS or role in PAGE_LAYOUT_ROLES:
        return True
    lowered = {name.lower() for name in names}
    if lowered & MAYBE_MENU_NAMES and is_mostly_links(tag):
        return True
    return bool(lowered & PAGE_LAYOUT_NAMES)


def is_mostly_links(tag: Tag) -> bool:
    linked = sum(len(link.get_text(strip=True)) for link in tag.find_all("a"))
    return linked >= 0.8 * len(tag.get_text(strip=True))


def as_list(value: object) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return value.split()
    return [str(item) for item in value]  # BeautifulSoup gives class as a list
