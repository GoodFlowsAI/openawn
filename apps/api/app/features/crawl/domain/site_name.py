"""A name for a new agent, from its home page's title.

Home page titles join the business name with a tagline or "Home":
"Green Valley School | Best CBSE school in Kochi", "Home - Amma's Kitchen".
We take the shortest part that isn't a generic word; with no title, the host name.
"""

import re
from urllib.parse import urlsplit

SEPARATORS = re.compile(r"\s+[|\-–—·:]\s+")
# "Home" and "welcome" in the languages of our first markets; add more as sites show them.
GENERIC = {
    "home", "home page", "homepage", "welcome", "index", "official website", "main",
    "होम", "मुख्य पृष्ठ", "स्वागत",  # Hindi
    "ഹോം", "പ്രധാന പേജ്", "സ്വാഗതം",  # Malayalam
    "முகப்பு", "முகப்புப் பக்கம்",  # Tamil
    "الرئيسية", "الصفحة الرئيسية", "مرحبا",  # Arabic
}  # fmt: skip


def name_from_title(title: str | None, site_url: str) -> str:
    parts = [part.strip() for part in SEPARATORS.split(title or "")]
    names = [part for part in parts if part and part.lower() not in GENERIC]
    if names:
        return min(names, key=len)
    host = (urlsplit(site_url).hostname or site_url).lower()
    return host.removeprefix("www.")
