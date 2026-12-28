"""For a site with no sitemap: the links on its home page, one level deep."""

from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from app.rag.loaders.site import clean_link, same_site


def same_site_links(html: str, page_url: str, site_url: str) -> list[str]:
    """Every http(s) link on the page that stays on the site, once each, in page order."""
    soup = BeautifulSoup(html, "lxml")
    links: list[str] = []
    seen: set[str] = set()
    for anchor in soup.find_all("a", href=True):
        url = clean_link(anchor["href"], page_url)
        if url is None or urlsplit(url).scheme not in ("http", "https"):
            continue  # not a valid address, or mailto:, tel:, javascript:
        if same_site(url, site_url) and url not in seen:
            seen.add(url)
            links.append(url)
    return links
