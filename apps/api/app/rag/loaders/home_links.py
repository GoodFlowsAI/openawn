"""For a site with no sitemap: the links on its home page, one level deep."""

from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from app.rag.loaders.site import normalise_url, same_site


def same_site_links(html: str, page_url: str, site_url: str) -> list[str]:
    """Every http(s) link on the page that stays on the site, once each, in page order."""
    soup = BeautifulSoup(html, "lxml")
    links: list[str] = []
    seen: set[str] = set()
    for anchor in soup.find_all("a", href=True):
        url = urljoin(page_url, anchor["href"].strip())
        if urlsplit(url).scheme not in ("http", "https"):
            continue  # mailto:, tel:, javascript:
        url = normalise_url(url)
        if same_site(url, site_url) and url not in seen:
            seen.add(url)
            links.append(url)
    return links
