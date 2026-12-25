"""The HTTP client every loader uses.

An honest user agent that names us and links to the project. No Accept-Language, so a
bilingual site serves its default version instead of the one a browser would ask for,
and no made-up Referer. Redirects are followed by fetch.py itself, one checked hop at a time.
"""

import httpx2

USER_AGENT = "OpenAwnBot/0.1 (+https://github.com/GoodFlowsAI/openawn)"
# The user-agent token robots.txt rules are matched against.
ROBOTS_NAME = "OpenAwnBot"


def make_client() -> httpx2.AsyncClient:
    """One client per crawl. Close it when the crawl ends (`async with make_client() as c:`)."""
    return httpx2.AsyncClient(
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.5",
        },
        follow_redirects=False,
        # fetch.py also limits the whole request, body included, to 15 s.
        timeout=httpx2.Timeout(15.0),
    )
