from bs4 import BeautifulSoup

from app.rag.cleaning.boilerplate import strip_boilerplate


def stripped(html: str) -> str:
    return strip_boilerplate(BeautifulSoup(html, "lxml")).get_text(" ")


def test_a_blog_post_keeps_the_title_in_its_own_header() -> None:
    html = (
        "<body><header>Site name</header><main><article>"
        '<header class="entry-header"><h1>Admissions are open</h1></header>'
        "<p>Apply by March.</p></article></main><footer>Site footer</footer></body>"
    )
    text = stripped(html)
    assert "Admissions are open" in text
    assert "Site name" not in text
    assert "Site footer" not in text


def test_a_shop_selling_cookies_keeps_its_products() -> None:
    html = '<main><div class="cookie-card">Chocolate chip cookies, 12 for 300 rupees</div></main>'
    assert "Chocolate chip cookies" in stripped(html)


def test_cookie_banners_go_wherever_they_are() -> None:
    html = (
        '<main><div class="cookie-banner">We use cookies</div>'
        '<div id="CybotCookiebotDialog">Allow all</div>'
        '<div class="consent-modal">Your privacy</div><p>Fees</p></main>'
    )
    text = stripped(html)
    assert "We use cookies" not in text
    assert "Allow all" not in text
    assert "Your privacy" not in text
    assert "Fees" in text


def test_div_menus_and_aria_roles_outside_the_content_go() -> None:
    html = (
        '<body><div class="site-header">Logo</div><div id="sidebar">Archive</div>'
        '<div role="navigation">Home About</div><div role="contentinfo">Footer text</div>'
        '<div class="modal" aria-modal="true">Subscribe</div>'
        "<main><p>Opening hours</p></main></body>"
    )
    text = stripped(html)
    for gone in ["Logo", "Archive", "Home About", "Footer text", "Subscribe"]:
        assert gone not in text
    assert "Opening hours" in text


def test_an_aside_inside_the_article_stays() -> None:
    html = "<article><p>Fees</p><aside>Note: fees rose in 2027.</aside></article>"
    assert "fees rose in 2027" in stripped(html)
