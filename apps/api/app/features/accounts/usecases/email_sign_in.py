"""Sign in with a one-time link sent by email (no passwords)."""

from collections.abc import Callable
from datetime import datetime, timedelta

from app.features.accounts.domain.email_address import clean_email
from app.features.accounts.domain.tokens import LINK_MINUTES, LINKS_PER_HOUR, new_token, token_hash
from app.features.accounts.domain.user import SignInFailedError, TooManyLinksError
from app.features.accounts.usecases.ports import AccountRepo, SendEmail
from app.features.accounts.usecases.sessions import start_session


async def send_sign_in_link(
    accounts: AccountRepo,
    send_email: SendEmail,
    email: str,
    link_for: Callable[[str], str],  # token -> the full link
    now: datetime,
) -> None:
    email = clean_email(email)
    if await accounts.links_since(email, now - timedelta(hours=1)) >= LINKS_PER_HOUR:
        raise TooManyLinksError(email)
    token = new_token()
    await accounts.add_link(email, token_hash(token), now + timedelta(minutes=LINK_MINUTES))
    text = (
        "Here is your link to sign in to OpenAwn:\n\n"
        f"{link_for(token)}\n\n"
        f"It works once, for {LINK_MINUTES} minutes. If you didn't ask for it, ignore this email."
    )
    await send_email(email, "Your OpenAwn sign-in link", text)


async def finish_email_sign_in(accounts: AccountRepo, token: str, now: datetime) -> str:
    """Returns a session token. Raises SignInFailedError for a used or expired link."""
    email = await accounts.use_link(token_hash(token), now)
    if email is None:
        raise SignInFailedError("This sign-in link has expired or was already used.")
    user = await accounts.user_by_email(email, None)
    return await start_session(accounts, user, now)
