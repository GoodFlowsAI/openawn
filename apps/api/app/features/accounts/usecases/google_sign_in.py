"""Sign in with Google: Google tells us the email; we trust only a verified one."""

from datetime import datetime

from app.features.accounts.domain.email_address import clean_email
from app.features.accounts.domain.user import SignInFailedError
from app.features.accounts.usecases.ports import AccountRepo, Google
from app.features.accounts.usecases.sessions import start_session


async def finish_google_sign_in(
    accounts: AccountRepo, google: Google, code: str, now: datetime
) -> str:
    profile = await google.profile(code)
    if not profile.email_verified:
        raise SignInFailedError("Google hasn't verified this email address.")
    user = await accounts.user_by_email(clean_email(profile.email), profile.name)
    return await start_session(accounts, user, now)
