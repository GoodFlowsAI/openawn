"""Split Markdown into sections by heading (#, ##, ###, ####), keeping every character.

LangChain's MarkdownHeaderTextSplitter would do this, but it deletes every character
Python calls "not printable" from each line. That includes the zero-width non-joiner
and joiner (U+200C, U+200D), which Malayalam, Hindi, Persian and other scripts use
inside words: "പാസ്‌പോർട്ട്" would lose its ZWNJ and be spelt differently. It also
turns blank lines into "  \\n". So we split by heading here, in plain code.
"""

import re
from dataclasses import dataclass

HEADING = re.compile(r"^(#{1,4})[ \t]+(.+?)[ \t#]*$")
CODE_FENCE = re.compile(r"^[ \t]*(```|~~~)")


@dataclass(frozen=True)
class Section:
    headings: tuple[str, ...]  # ("Admissions", "Fees"); () before the first heading
    text: str  # starts with its own heading line


def split_by_heading(markdown: str) -> list[Section]:
    sections: list[Section] = []
    open_headings: dict[int, str] = {}  # level -> text of the heading open at that level
    headings: tuple[str, ...] = ()
    lines: list[str] = []
    in_code = False

    for line in markdown.split("\n"):
        if CODE_FENCE.match(line):
            in_code = not in_code  # a "# comment" inside code is not a heading
        match = None if in_code else HEADING.match(line)
        if match:
            if has_body(lines):
                add_section(sections, headings, lines)
                lines = []
            # else: a heading with no text of its own ("# Fees" right before
            # "## Grade 1") stays in `lines` and opens the next section.
            level, text = len(match.group(1)), match.group(2).strip()
            open_headings = {lvl: t for lvl, t in open_headings.items() if lvl < level}
            open_headings[level] = text
            headings = tuple(open_headings[lvl] for lvl in sorted(open_headings))
        lines.append(line)

    add_section(sections, headings, lines)
    return sections


def has_body(lines: list[str]) -> bool:
    """True when the lines hold more than headings and blank lines."""
    return any(line.strip() and not HEADING.match(line) for line in lines)


def add_section(sections: list[Section], headings: tuple[str, ...], lines: list[str]) -> None:
    text = "\n".join(lines).strip()
    if text:
        sections.append(Section(headings, text))
