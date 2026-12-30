"""Start, read and end a signed-in session."""

from datetime import datetime, timedelta

from app.features.accounts.domain.tokens import SESSION_DAYS, new_token, token_hash
from app.features.accounts.domain.user import User
from app.features.accounts.usecases.ports import AccountRepo


async def start_session(accounts: AccountRepo, user: User, now: datetime) -> str:
    """Returns the token for the cookie."""
    token = new_token()
    await accounts.add_session(user.id, token_hash(token), now + timedelta(days=SESSION_DAYS))
    return token


async def current_user(accounts: AccountRepo, token: str | None, now: datetime) -> User | None:
    if not token:
        return None
    return await accounts.user_for_session(token_hash(token), now)


async def sign_out(accounts: AccountRepo, token: str | None) -> None:
    if token:
        await accounts.delete_session(token_hash(token))
