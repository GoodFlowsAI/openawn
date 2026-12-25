"""Markup that isn't text never reaches a chunk: comments, doctype, processing
instructions. Seen on real sites: React's streaming markers and page-builder notes."""

from app.rag.cleaning.clean_page import clean_page

BODY = " ".join(["Office hours are Monday to Friday, eight to five."] * 12)


def page(inside: str) -> str:
    return f"""<?xml version="1.0"?><!DOCTYPE html><html><head><title>Contact</title></head>
    <body><main><!--$?--><template id="B:0"></template><!--/$-->
    <div><!-- Block section --><h1>Contact us</h1>{inside}<!-- animated shapes --></div>
    <section><p>{BODY}</p><!--$--></section></main></body></html>"""


def test_comments_and_markers_are_not_page_text() -> None:
    text = clean_page(page("<div>Call +971 56 962 0202 <!-- phone --> today.</div>")).text

    for junk in ["$?", "/$", "Block section", "animated shapes", "phone -->", "xml", "DOCTYPE"]:
        assert junk not in text
    assert "Call +971 56 962 0202" in text
    assert "Office hours are Monday to Friday" in text
