"""Our own converter: every piece of text stays where the page puts it."""

from bs4 import BeautifulSoup

from app.rag.cleaning.fallback import html_to_markdown


def markdown(body: str) -> list[str]:
    return html_to_markdown(BeautifulSoup(f"<body>{body}</body>", "lxml")).split("\n\n")


def test_a_price_stays_under_its_own_heading() -> None:
    cards = (
        "<div><h2>Veg thali</h2>220 rupees</div>"
        "<div><h2>Fish thali</h2>340 rupees <p>Served until 3 pm</p> except Sunday</div>"
    )
    assert markdown(cards) == [
        "## Veg thali",
        "220 rupees",
        "## Fish thali",
        "340 rupees",
        "Served until 3 pm",
        "except Sunday",
    ]


def test_links_stay_inside_their_sentence() -> None:
    body = (
        '<div>Delivery to <a href="/a">Aluva</a> costs 60 rupees, '
        'to <a href="/k">Kakkanad</a> 120 rupees.<p>Call us</p></div>'
    )
    assert markdown(body) == [
        "Delivery to Aluva costs 60 rupees, to Kakkanad 120 rupees.",
        "Call us",
    ]


def test_links_next_to_each_other_do_not_join_into_one_word() -> None:
    assert markdown("<div><a>Lunch</a><a>Dinner</a></div>") == ["Lunch Dinner"]


def test_a_link_around_a_card_keeps_its_heading_and_text_apart() -> None:
    card = '<a href="/x"><h3>Catering</h3><p>For 20 people or more</p></a>'
    assert markdown(card) == ["### Catering", "For 20 people or more"]


def test_a_price_list_becomes_a_table_with_its_column_names() -> None:
    table = (
        "<table><tr><th>Class</th><th>Fee</th></tr>"
        "<tr><td>1 to 4</td><td>18,000</td></tr><tr><td>5 to 7</td><td>21,000</td></tr></table>"
    )
    assert markdown(table) == [
        "| Class | Fee |\n| --- | --- |\n| 1 to 4 | 18,000 |\n| 5 to 7 | 21,000 |"
    ]


def test_a_table_used_for_layout_is_read_as_normal_text() -> None:
    table = "<table><tr><td><h2>Hours</h2>9 to 5</td><td><h2>Phone</h2>0484</td></tr></table>"
    assert markdown(table) == ["## Hours", "9 to 5", "## Phone", "0484"]


def test_list_items_and_comments() -> None:
    body = "<ul><li>Idli</li><li>Dosa <b>45</b> rupees<!-- was 40 --></li></ul>"
    assert markdown(body) == ["- Idli", "- Dosa 45 rupees"]
