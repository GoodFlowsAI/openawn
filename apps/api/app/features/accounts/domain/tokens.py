"""Random tokens for sessions and sign-in links. The database keeps only their hash,
so a copy of the database can't be used to sign in."""

import hashlib
import secrets

SESSION_DAYS = 30
LINK_MINUTES = 15
LINKS_PER_HOUR = 5  # sign-in emails to one address


def new_token() -> str:
    return secrets.token_urlsafe(32)


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
