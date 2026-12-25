"""An owner: the person who signed in and owns agents."""

import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class User:
    id: uuid.UUID
    email: str
    name: str | None


@dataclass(frozen=True)
class GoogleProfile:
    email: str
    email_verified: bool
    name: str | None


class SignInFailedError(Exception):
    """A link that expired or was used, or a Google sign-in that didn't finish."""


class TooManyLinksError(Exception):
    """Too many sign-in emails to one address in an hour."""
