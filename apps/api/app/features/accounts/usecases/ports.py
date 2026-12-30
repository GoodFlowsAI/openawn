"""What the accounts use cases need from outside. repo/account_repo.py implements
AccountRepo; app/google_client.py implements Google; core/email.py sends email."""

import uuid
from collections.abc import Awaitable, Callable
from datetime import datetime
from typing import Protocol

from app.features.accounts.domain.user import GoogleProfile, User

# (to, subject, text)
SendEmail = Callable[[str, str, str], Awaitable[None]]


class AccountRepo(Protocol):
    async def get_user(self, user_id: uuid.UUID) -> User | None: ...

    async def user_by_email(self, email: str, name: str | None) -> User:
        """The user with this email, added if new; a name fills in an empty one."""

    async def add_session(
        self, user_id: uuid.UUID, token_hash: str, expires_at: datetime
    ) -> None: ...

    async def user_for_session(self, token_hash: str, now: datetime) -> User | None:
        """The signed-in user, or None if the session is unknown or expired."""

    async def delete_session(self, token_hash: str) -> None: ...

    async def add_link(self, email: str, token_hash: str, expires_at: datetime) -> None: ...

    async def links_since(self, email: str, since: datetime) -> int:
        """How many sign-in links were sent to this address since then."""

    async def use_link(self, token_hash: str, now: datetime) -> str | None:
        """The link's email if it is unused and not expired; marks it used."""


class Google(Protocol):
    def sign_in_url(self, state: str) -> str: ...

    async def profile(self, code: str) -> GoogleProfile:
        """Raises SignInFailedError when Google refuses the code."""
