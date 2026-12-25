import hashlib

import pytest

from app.rag.cleaning.clean_page import clean_page
from tests.rag.cleaning.helpers import read_page


def test_menus_footers_and_cookie_banners_are_gone() -> None:
    page = clean_page(read_page("school_en.html"))
    for boilerplate in [
        "Skip to content",
        "Call us",
        "About us",
        "Accept all cookies",
        "uses cookies",
        "Latest news",
        "Copyright",
        "Privacy policy",
        "dataLayer",
        "font-family",
    ]:
        assert boilerplate not in page.text


def test_headings_lists_and_text_are_kept_as_markdown() -> None:
    page = clean_page(read_page("school_en.html"))
    assert page.text.startswith("# Fees and admissions")
    assert "\n## How to apply\n" in page.text
    assert "\n### School bus\n" in page.text
    assert "- Grades 5 to 7: 21,000 rupees a quarter" in page.text
    assert "A late fee of 500 rupees applies" in page.text
    assert page.title == "Fees and admissions | Green Valley School"
    assert not page.too_little_text


def test_a_home_page_keeps_its_hero_and_card_headings() -> None:
    page = clean_page(read_page("home_en.html"))
    assert page.method == "fallback"  # trafilatura drops the hero heading
    assert page.text.startswith("# Kerala home cooking in the heart of Kochi")
    assert "Fresh fish curry, appam and stew" in page.text
    for card in ["## Open every day", "## Free parking", "## Home delivery"]:
        assert card in page.text
    assert "Instagram" not in page.text  # footer
    assert "Menu" not in page.text  # menu in the header


@pytest.mark.parametrize(
    ("name", "heading", "phrase", "banner"),
    [
        ("fees_hi.html", "# फीस और प्रवेश", "पांच सौ रुपये का विलंब शुल्क", "कुकीज़"),
        ("fees_ml.html", "# ഫീസ്, പ്രവേശനം", "അഞ്ഞൂറ് രൂപ പിഴ", "കുക്കികൾ"),
        ("fees_ar.html", "# الرسوم والتسجيل", "غرامة تأخير قدرها خمسمائة", "ملفات تعريف"),
    ],
)
def test_every_language_comes_through_whole(
    name: str, heading: str, phrase: str, banner: str
) -> None:
    page = clean_page(read_page(name))
    assert page.text.startswith(heading)
    assert phrase in page.text
    assert banner not in page.text
    assert "\ufffd" not in page.text  # no broken characters
    assert not page.too_little_text


def test_a_page_with_too_little_text_is_marked() -> None:
    page = clean_page(read_page("tiny.html"))
    assert page.too_little_text
    assert page.word_count < 50


def test_same_html_gives_the_same_text_and_hash() -> None:
    html = read_page("school_en.html")
    first, second = clean_page(html), clean_page(html)
    assert first.text == second.text
    assert first.content_hash == second.content_hash
    assert first.content_hash == hashlib.sha256(first.text.encode()).hexdigest()


def test_a_new_cookie_banner_does_not_change_the_hash() -> None:
    html = read_page("school_en.html")
    changed = html.replace("This website uses cookies", "We use cookies and similar tools")
    assert clean_page(html).content_hash == clean_page(changed).content_hash


def test_a_change_in_the_content_changes_the_hash() -> None:
    html = read_page("school_en.html")
    changed = html.replace("500 rupees", "600 rupees")
    assert clean_page(html).content_hash != clean_page(changed).content_hash


def test_title_falls_back_to_og_title_then_h1() -> None:
    og = '<html><head><meta property="og:title" content="Our menu"></head><body></body></html>'
    assert clean_page(og).title == "Our menu"
    h1 = "<html><body><main><h1>Contact  us</h1></main></body></html>"
    assert clean_page(h1).title == "Contact us"
    assert clean_page("<html><body><p>Hi</p></body></html>").title is None
