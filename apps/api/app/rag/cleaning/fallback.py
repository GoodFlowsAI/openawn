"""Our own HTML -> Markdown, for pages trafilatura keeps too little of.

trafilatura is tuned for articles. A home page is mostly a hero line, a few cards
and buttons, which it may drop. This keeps every heading, paragraph, list item and
table that survived boilerplate.py.

Text is written strictly in page order. A price must stay under the dish it belongs
to: a line in the wrong place becomes a wrong answer.
"""

from bs4 import BeautifulSoup, NavigableString, Tag

HEADINGS = {"h1": 1, "h2": 2, "h3": 3, "h4": 4, "h5": 5, "h6": 6}
# Each of these starts a new line of text.
BLOCKS = {
    "p", "div", "section", "article", "main", "ul", "ol", "li", "table", "tr", "td", "th",
    "dl", "dd", "dt", "blockquote", "figure", "figcaption", "pre", "address", "details",
    "summary", "caption", "label", "button",
}  # fmt: skip
# Text-level tags: their words belong to the sentence around them.
INLINE = {
    "a", "span", "strong", "b", "em", "i", "small", "u", "s", "code", "sup", "sub", "br", "mark",
    "font", "time", "abbr", "cite", "q", "del", "ins", "bdi",
}  # fmt: skip


def html_to_markdown(soup: BeautifulSoup) -> str:
    lines: list[str] = []
    write_block(soup.body or soup, lines)
    return "\n\n".join(line for line in lines if any(char.isalnum() for char in line))


def write_block(tag: Tag, lines: list[str]) -> None:
    """Add the tag's headings, text and inner blocks to lines, in page order."""
    first = len(lines)
    sentence: list[str] = []  # text and inline tags waiting to be written as one line

    def end_line() -> None:
        text = clean_spaces("".join(sentence))
        if text:
            lines.append(text)
        sentence.clear()

    for child in tag.children:
        if type(child) is NavigableString:  # not its subclasses: comments are not text
            sentence.append(str(child))
        elif not isinstance(child, Tag):
            continue
        elif is_inline(child):
            if isinstance(child.previous_sibling, Tag):
                sentence.append(" ")  # <a>Lunch</a><a>Dinner</a>
            sentence.append(child.get_text(" ") or " ")
        else:
            end_line()
            if child.name in HEADINGS:
                write_heading(child, lines)
            elif child.name == "table" and is_data_table(child):
                lines.append(table_to_markdown(child))
            else:
                write_block(child, lines)
    end_line()

    if tag.name == "li" and len(lines) > first and not lines[first].startswith("#"):
        lines[first] = "- " + lines[first]


def is_inline(tag: Tag) -> bool:
    """A link around a whole card (<a><h3>...</h3><p>...</p></a>) is not inline."""
    return tag.name in INLINE and tag.find([*BLOCKS, *HEADINGS]) is None


def write_heading(tag: Tag, lines: list[str]) -> None:
    text = clean_spaces(tag.get_text(" "))
    if text:
        lines.append("#" * HEADINGS[tag.name] + " " + text)


def is_data_table(table: Tag) -> bool:
    """False for a table used only to lay out the page: it holds headings or more tables."""
    if table.find(["table", *HEADINGS]):
        return False
    return any(len(row.find_all(["td", "th"])) > 1 for row in table.find_all("tr"))


def table_to_markdown(table: Tag) -> str:
    rows = []
    for row in table.find_all("tr"):
        cells = [clean_spaces(cell.get_text(" ")) for cell in row.find_all(["td", "th"])]
        if any(cells):
            rows.append(cells)
    if not rows:
        return ""
    width = max(len(row) for row in rows)
    lines = []
    for row in rows:
        cells = [cell.replace("|", "\\|") for cell in row] + [""] * (width - len(row))
        lines.append("| " + " | ".join(cells) + " |")
    lines.insert(1, "|" + " --- |" * width)
    caption = table.find("caption")
    title = clean_spaces(caption.get_text(" ")) if caption else ""
    return "\n".join([title, "", *lines] if title else lines)


def clean_spaces(text: str) -> str:
    """Any run of spaces and line breaks -> one space."""
    return " ".join(text.split())
