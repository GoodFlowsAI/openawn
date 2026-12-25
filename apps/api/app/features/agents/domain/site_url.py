"""The website address an owner types, checked and written one way.

Owners type "example.com", "Example.com/", "https://www.example.com/#top". We store
https://example.com/ style: a scheme, a lower-case host, no default port, no fragment.
The path and query keep their case: on many servers /About and /about differ.
"""

from urllib.parse import urlsplit, urlunsplit

MAX_LENGTH = 2048
DEFAULT_PORTS = {"http": 80, "https": 443}


class InvalidSiteUrl(ValueError):
    """The message says what's wrong, in words an owner understands."""


def normalise_site_url(raw: str) -> str:
    text = raw.strip()
    if not text:
        raise InvalidSiteUrl("Enter your website's address")
    if len(text) > MAX_LENGTH:
        raise InvalidSiteUrl("That address is too long")
    if "://" not in text:
        text = "https://" + text  # "example.com" is what most owners type
    try:
        parts = urlsplit(text)
        port = parts.port
    except ValueError as error:  # a port that isn't a number, a broken IPv6 address
        raise InvalidSiteUrl("That doesn't look like a website address") from error

    scheme = parts.scheme.lower()
    if scheme not in DEFAULT_PORTS:
        raise InvalidSiteUrl("Only http and https addresses can be imported")
    host = (parts.hostname or "").lower()
    if not host:
        raise InvalidSiteUrl("The address has no host name")
    if parts.username or parts.password:
        raise InvalidSiteUrl("Addresses with a user name or password can't be imported")

    netloc = host if port in (None, DEFAULT_PORTS[scheme]) else f"{host}:{port}"
    if ":" in host:  # an IPv6 address goes back in brackets
        netloc = netloc.replace(host, f"[{host}]", 1)
    return urlunsplit((scheme, netloc, parts.path or "/", parts.query, ""))
