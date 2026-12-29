"""robots.txt: where the site's sitemaps are, and which pages we may fetch.

We obey the rules written for OpenAwnBot (or for every bot). A missing robots.txt means no
rules (RFC 9309). One we couldn't read (a timeout, a 503) means no rules either, but then
we don't know which sitemaps it lists, so a re-sync must not delete anything.
"""

from dataclasses import dataclass, field
from urllib.robotparser import RobotFileParser

from app.rag.loaders.fetch import Fetcher
from app.rag.loaders.http_client import ROBOTS_NAME
from app.rag.loaders.site import home_url


@dataclass
class Robots:
    rules: RobotFileParser | None = None  # None: no robots.txt, everything allowed
    sitemaps: list[str] = field(default_factory=list)
    read: bool = True  # False: the site may have a robots.txt, but we couldn't read it

    def allows(self, url: str) -> bool:
        return self.rules is None or self.rules.can_fetch(ROBOTS_NAME, url)


def parse_robots(text: str) -> Robots:
    rules = RobotFileParser()
    rules.parse(text.splitlines())
    return Robots(rules=rules, sitemaps=list(rules.site_maps() or []))


async def load_robots(fetcher: Fetcher, site_url: str) -> Robots:
    result = await fetcher.fetch(home_url(site_url) + "robots.txt", site_url)
    if result.status != "ok" or result.text is None:
        return Robots(read=result.missing)
    return parse_robots(result.text)
