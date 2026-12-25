"""Cleaning: a fetched HTML page -> clean Markdown with its headings, ready to chunk.

One context per file:

  clean_page.py   the entry point: HTML -> CleanPage (title, Markdown, word count, hash)
  boilerplate.py  remove menus, headers, footers, cookie banners, scripts
  extract.py      trafilatura: the main content as Markdown
  fallback.py     our own HTML -> Markdown, when trafilatura keeps too little
  words.py        count words in any language, including ones written without spaces

Crawled text is untrusted: it is stored as it is and never becomes instructions.
"""
