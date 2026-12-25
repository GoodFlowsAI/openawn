import pytest

from app.rag.loaders.site import home_url, normalise_url, same_site, site_key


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
