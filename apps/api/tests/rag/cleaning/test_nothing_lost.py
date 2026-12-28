"""Whole pages where trafilatura drops something a visitor may ask about."""

from app.rag.cleaning.clean_page import clean_page
from app.rag.cleaning.kept_enough import contacts, kept_enough

ABOUT = "We cook fresh food every day for families and offices across Kochi and nearby towns. " * 5


def page(body: str) -> str:
    main = f"<main><h1>Our kitchen</h1>{body}</main>"
    return f"<html><head><title>T</title></head><body>{main}</body></html>"


def test_a_faq_keeps_its_questions_with_their_answers() -> None:
    faq = {
        "Do you have parking?": "No, we do not have one. Street parking is free after six.",
        "Is there a delivery fee?": "Yes, sixty rupees inside the city, on working days only.",
        "Can I pay by card?": "No, only cash and bank transfer are accepted at the counter.",
        "Do you cater for weddings?": "Yes, for up to three hundred guests with a week of notice.",
    }
    items = "".join(
        '<div class="accordion-item"><h2 class="accordion-header">'
        f'<button class="accordion-button" type="button">{question}</button></h2>'
        f'<div class="accordion-collapse"><div class="accordion-body">{answer}</div></div></div>'
        for question, answer in faq.items()
    )
    text = clean_page(page(f'<div class="accordion">{items}</div>')).text
    for question, answer in faq.items():
        assert text.index(question) < text.index(answer)


def test_a_block_with_only_a_phone_and_email_is_kept() -> None:
    contact = (
        '<div><a href="tel:+914842345678">+91 484 234 5678</a></div>'
        '<div><a href="mailto:hello@kitchen.example">hello@kitchen.example</a></div>'
    )
    text = clean_page(page(f"<p>{ABOUT}</p>{contact}")).text
    assert "+91 484 234 5678" in text
    assert "hello@kitchen.example" in text


def test_a_restaurant_menu_is_content_but_a_site_menu_is_not() -> None:
    html = (
        "<html><body>"
        '<div class="menu"><a href="/">Home</a> <a href="/story">Our story</a></div>'
        f"<h1>Our kitchen</h1><p>{ABOUT}</p>"
        '<section id="menu"><h2>Lunch</h2><div><h3>Veg thali</h3>220 rupees</div></section>'
        "</body></html>"
    )
    text = clean_page(html).text
    assert text.index("Veg thali") < text.index("220 rupees")
    assert "Our story" not in text


def test_a_list_of_links_is_content() -> None:
    # A university lists its courses as links, a shop its products.
    courses = (
        '<ul><li><a href="/a">Aerospace Engineering</a></li><li><a href="/c">Law</a></li></ul>'
    )
    text = clean_page(page(f"<p>{ABOUT}</p><h2>Courses</h2>{courses}")).text
    assert "- Aerospace Engineering" in text
    assert "- Law" in text


def test_skip_links_go_but_questions_that_open_an_answer_stay() -> None:
    html = (
        '<html><body><div><a href="#main">मुख्य सामग्री पर जाएं</a></div>'
        f"<h1>Our kitchen</h1><p>{ABOUT}</p>"
        '<div><a href="#q1">Do you have parking?</a></div><div id="q1">No, we do not.</div>'
        "</body></html>"
    )
    text = clean_page(html).text
    assert text.startswith("# Our kitchen")
    assert text.index("Do you have parking?") < text.index("No, we do not.")


def test_kept_enough_accepts_a_tidier_copy_of_the_same_page() -> None:
    everything = f"## Fees\n\n{ABOUT}\n\nshare this"
    assert kept_enough(f"## **Fees**\n\n{ABOUT}", everything)
    assert not kept_enough(ABOUT, everything)  # the heading is gone


def test_contacts_ignore_how_a_number_is_written() -> None:
    assert contacts("Call (0484) 234-5678") == contacts("Call 0484 234 5678")
    assert contacts("Fees are 18,000 and 21,000 rupees in 2026") == set()
