import pytest

from app.rag.loaders.site import clean_link, home_url, normalise_url, same_site, site_key


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://Example.COM", "https://example.com/"),
        ("https://example.com:443/About#team", "https://example.com/About"),
        ("http://example.com:80/a?b=1", "http://example.com/a?b=1"),
        ("http://example.com:8080/a", "http://example.com:8080/a"),
        ("  https://example.com/fees/  ", "https://example.com/fees/"),
    ],
)
def test_normalise_url(url: str, expected: str) -> None:
    assert normalise_url(url) == expected


def test_www_and_the_bare_domain_are_one_site() -> None:
    assert site_key("https://www.example.com/a") == "example.com"
    assert same_site("https://www.example.com/a", "https://example.com/")
    assert same_site("http://EXAMPLE.com/a", "https://www.example.com/")


def test_other_hosts_are_other_sites() -> None:
    assert not same_site("https://blog.example.com/", "https://example.com/")
    assert not same_site("https://example.org/", "https://example.com/")


def test_home_url() -> None:
    assert home_url("https://Example.com/admissions/fees?x=1#top") == "https://example.com/"


@pytest.mark.parametrize(
    "link", ["http://[your-site]/x", "http://[bad/", "http://example.com:99999/"]
)
def test_a_link_that_is_not_a_valid_address_is_dropped(link: str) -> None:
    assert clean_link(link, "https://example.com/") is None


def test_clean_link_makes_a_full_url() -> None:
    assert clean_link(" /Fees#top ", "https://Example.com/about") == "https://example.com/Fees"
