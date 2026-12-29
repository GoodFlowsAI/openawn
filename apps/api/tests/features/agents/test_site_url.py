import pytest

from app.features.agents.domain.site_url import InvalidSiteUrl, normalise_site_url


@pytest.mark.parametrize(
    ("typed", "stored"),
    [
        ("example.com", "https://example.com/"),
        ("  Example.COM  ", "https://example.com/"),
        ("HTTPS://Example.com:443/About#team", "https://example.com/About"),
        ("http://example.com:80", "http://example.com/"),
        ("https://example.com:8443/shop?lang=ml", "https://example.com:8443/shop?lang=ml"),
        ("https://www.example.co.in/", "https://www.example.co.in/"),
        ("https://[2001:db8::1]/", "https://[2001:db8::1]/"),
    ],
)
def test_addresses_are_stored_one_way(typed: str, stored: str) -> None:
    assert normalise_site_url(typed) == stored


@pytest.mark.parametrize(
    ("typed", "reason"),
    [
        ("", "Enter your website"),
        ("   ", "Enter your website"),
        ("ftp://example.com", "Only http and https"),
        ("javascript://alert(1)", "Only http and https"),
        ("https://", "no host name"),
        ("https://user:secret@example.com", "user name or password"),
        ("https://example.com:notaport/", "doesn't look like"),
        ("https://example.com/" + "a" * 2100, "too long"),
    ],
)
def test_addresses_we_wont_import(typed: str, reason: str) -> None:
    with pytest.raises(InvalidSiteUrl, match=reason):
        normalise_site_url(typed)
