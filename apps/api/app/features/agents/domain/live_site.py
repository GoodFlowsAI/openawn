"""Is the widget running on the agent's own website? Then the agent is live.

The page's host must be the site's host, with or without www, or one of its
subdomains (shop.example.com for example.com). A test page on localhost isn't.
"""

from urllib.parse import urlsplit


def is_on_site(site_url: str, page_host: str | None) -> bool:
    if not page_host:
        return False
    site = (urlsplit(site_url).hostname or "").lower().removeprefix("www.")
    page = page_host.lower().removeprefix("www.")
    return bool(site) and (page == site or page.endswith("." + site))
