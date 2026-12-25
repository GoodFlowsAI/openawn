import pytest

from app.features.accounts.domain.email_address import InvalidEmailError, clean_email
from app.features.accounts.domain.next_path import safe_next
from app.features.accounts.domain.tokens import new_token, token_hash


def test_emails_are_trimmed_and_lowercased() -> None:
    assert clean_email("  Asha@Example.COM ") == "asha@example.com"


@pytest.mark.parametrize(
    "text", ["", "asha", "asha@", "@example.com", "a@b", "a b@c.com", "a@@b.com"]
)
def test_bad_emails_are_refused(text: str) -> None:
    with pytest.raises(InvalidEmailError):
        clean_email(text)


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("/a/1/install", "/a/1/install"),
        ("//evil.example", "/"),
        ("https://evil.example", "/"),
        ("/\\evil.example", "/"),
        (None, "/"),
    ],
)
def test_sign_in_only_returns_to_our_own_pages(path: str | None, expected: str) -> None:
    assert safe_next(path) == expected


def test_tokens_are_random_and_stored_as_hashes() -> None:
    first, second = new_token(), new_token()
    assert first != second and len(first) >= 40
    assert token_hash(first) != first and len(token_hash(first)) == 64
