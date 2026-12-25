"""Loading a website: find its pages and fetch them safely.

One context per file, in the order an import uses them:

  find_pages.py   the entry point: a site's URL -> the pages to import (home page first)
  url_safety.py   only public http(s) addresses, checked again on every redirect hop
  site.py         one site: www. and the bare domain are the same; one way to write a URL
  http_client.py  the HTTP client: honest OpenAwnBot user agent, no Accept-Language
  fetch.py        fetch one URL or many (8 at a time): 15 s, 5 MB, ok / skipped / failed
  robots.py       robots.txt: the sitemaps it lists and the pages we may fetch
  sitemap.py      read sitemaps and nested indexes (the only file that imports LangChain)
  home_links.py   a site with no sitemap: the links on its home page
  pick_urls.py    up to 200 pages: home first, then shorter paths

A crawl uses them like this:

    async with make_client() as client:
        fetcher = Fetcher(client)
        site = await find_pages(fetcher, "https://example.com")
        pages = await fetcher.fetch_pages(site.page_urls[1:26], site.site_url)
"""
