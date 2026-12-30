"""How routes get the account repo, email, Google and the signed-in user.
Other features' routes use optional_user and require_user. Tests swap these with
app.dependency_overrides."""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, HTTPException, Request

from app.core.config import Settings, get_settings
from app.core.database import SessionLocal
from app.core.email import send_email
from app.features.accounts.app.cookies import session_token
from app.features.accounts.app.google_client import GoogleOAuth
from app.features.accounts.domain.user import User
from app.features.accounts.repo.account_repo import SqlAccountRepo
from app.features.accounts.usecases.ports import AccountRepo, Google, SendEmail
from app.features.accounts.usecases.sessions import current_user


def settings() -> Settings:
    return get_settings()


def account_repo() -> AccountRepo:
    return SqlAccountRepo(SessionLocal)


def email_sender(config: Annotated[Settings, Depends(settings)]) -> SendEmail:
    async def send(to: str, subject: str, text: str) -> None:
        await send_email(config, to, subject, text)

    return send


def google(config: Annotated[Settings, Depends(settings)]) -> Google | None:
    """None when GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET aren't set."""
    if not (config.google_client_id and config.google_client_secret):
        return None
    redirect = f"{config.api_url}/auth/google/callback"
    return GoogleOAuth(config.google_client_id, config.google_client_secret, redirect)


async def optional_user(
    request: Request, accounts: Annotated[AccountRepo, Depends(account_repo)]
) -> User | None:
    return await current_user(accounts, session_token(request), datetime.now(UTC))


async def require_user(user: Annotated[User | None, Depends(optional_user)]) -> User:
    if user is None:
        raise HTTPException(status_code=401, detail="Please sign in.")
    return user
