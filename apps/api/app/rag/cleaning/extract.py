"""The main content of a page as Markdown, with trafilatura.

Headings come out as #, ##; lists as "- "; tables as Markdown tables. Links and
images are dropped: chunks cite the page itself, not the links on it.
"""

import trafilatura


def extract_markdown(html: str) -> str | None:
    """None when trafilatura finds no main content."""
    return trafilatura.extract(
        html,
        output_format="markdown",
        include_formatting=True,  # keeps headings, which chunking splits on
        include_tables=True,
        include_links=False,
        include_images=False,
        include_comments=False,
        favor_recall=True,  # keep more rather than less; boilerplate.py already ran
        deduplicate=False,
    )
