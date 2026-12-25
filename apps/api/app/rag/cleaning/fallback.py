"""Our own HTML -> Markdown, for pages trafilatura keeps too little of.

trafilatura is tuned for articles. A home page is mostly a hero line, a few cards
and buttons, which it may drop. This keeps every heading, paragraph, list item and
table cell that survived boilerplate.py, in page order.
"""

from bs4 import BeautifulSoup, NavigableString, Tag

HEADINGS = {"h1": 1, "h2": 2, "h3": 3, "h4": 4, "h5": 5, "h6": 6}
# Each of these starts a new line of text.
BLOCKS = {
    "p", "div", "section", "article", "main", "li", "td", "th", "tr", "dd", "dt",
    "blockquote", "figcaption", "pre", "address", "summary", "caption", "label", "a", "button",
}  # fmt: skip
# Text-level tags: their words belong to the line around them.
INLINE = {"span", "strong", "b", "em", "i", "small", "u", "code", "sup", "sub", "br", "mark"}


def html_to_markdown(soup: BeautifulSoup) -> str:
    lines: list[str] = []
    body = soup.body or soup
    walk(body, lines)
    return "\n\n".join(line for line in lines if line)


def walk(tag: Tag, lines: list[str]) -> None:
    """Heading -> "## text"; a block with its own text -> one line; otherwise go deeper."""
    for child in tag.children:
        if isinstance(child, NavigableString):
            continue  # loose text is collected by its parent block
        if not isinstance(child, Tag):
            continue
        if child.name in HEADINGS:
            text = clean_spaces(child.get_text(" "))
            if text:
                lines.append("#" * HEADINGS[child.name] + " " + text)
        elif has_block_children(child):
            own = clean_spaces(" ".join(own_text(child)))
            if own:
                lines.append(prefix(child) + own)
            walk(child, lines)
        else:
            text = clean_spaces(child.get_text(" "))
            if text and (child.name in BLOCKS or child.name not in INLINE):
                lines.append(prefix(child) + text)


def has_block_children(tag: Tag) -> bool:
    return any(
        isinstance(child, Tag) and (child.name in BLOCKS or child.name in HEADINGS)
        for child in tag.children
    )


def own_text(tag: Tag) -> list[str]:
    """Text sitting directly in this tag or its inline children, not in its blocks."""
    parts = []
    for child in tag.children:
        if isinstance(child, NavigableString):
            parts.append(str(child))
        elif isinstance(child, Tag) and child.name in INLINE:
            parts.append(child.get_text(" "))
    return parts


def prefix(tag: Tag) -> str:
    return "- " if tag.name == "li" else ""


def clean_spaces(text: str) -> str:
    return " ".join(text.split())
