"""What counts as one website, and the one way we write its URLs.

www.example.com and example.com are the same site. A URL is stored with a lower-case
scheme and host, no fragment and no default port, so the same page is never saved twice.
"""

from urllib.parse import urljoin, urlsplit, urlunsplit

DEFAULT_PORTS = {"http": 80, "https": 443}


def normalise_url(url: str) -> str:
    """https://Example.com:443/About#team -> https://example.com/About

    The path and query keep their case: on many servers /About and /about differ.
    An empty path becomes "/".
    """
    parts = urlsplit(url.strip())
    scheme = parts.scheme.lower()
    host = (parts.hostname or "").lower()
    port = parts.port
    netloc = host if port in (None, DEFAULT_PORTS.get(scheme)) else f"{host}:{port}"
    path = parts.path or "/"
    return urlunsplit((scheme, netloc, path, parts.query, ""))


def clean_link(link: str, page_url: str = "") -> str | None:
    """A link found on a site -> its full URL, or None when it isn't a valid address.

    Real sites contain mistakes such as http://[your-site]/x. Skip those: one bad link
    must never stop an import.
    """
    try:
        return normalise_url(urljoin(page_url, link.strip()))
    except ValueError:
        return None


def site_key(url: str) -> str:
    """The host without "www.", so both spellings of a site compare equal."""
    host = (urlsplit(url).hostname or "").lower()
    return host.removeprefix("www.")


def same_site(url: str, site_url: str) -> bool:
    return site_key(url) == site_key(site_url)


def home_url(url: str) -> str:
    """The site's home page: https://example.com/fees -> https://example.com/"""
    parts = urlsplit(normalise_url(url))
    return urlunsplit((parts.scheme, parts.netloc, "/", "", ""))
