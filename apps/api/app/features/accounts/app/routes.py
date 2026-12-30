"""Sign-in: Google, or a one-time email link. Both end with the session cookie set
and a redirect to the web app (APP_URL + next).

GET  /auth/google/start?next=   -> Google -> GET /auth/google/callback
POST /auth/email {email, next}  -> email  -> GET /auth/email/verify?token=&next=
GET  /auth/me, POST /auth/logout

The web app calls the API through its own /api path, so the cookie is first-party.
"""

import logging
from dataclasses import asdict
from datetime import UTC, datetime
from typing import Annotated
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse

from app.core.config import Settings
from app.core.email import EmailError
from app.features.accounts.app.cookies import (
    STATE_COOKIE,
    clear_session,
    session_token,
    set_session,
)
from app.features.accounts.app.dependencies import (
    account_repo,
    email_sender,
    google,
    require_user,
    settings,
)
from app.features.accounts.app.schemas import EmailSignInRequest, UserResponse
from app.features.accounts.domain.email_address import InvalidEmailError
from app.features.accounts.domain.next_path import safe_next
from app.features.accounts.domain.tokens import new_token
from app.features.accounts.domain.user import SignInFailedError, TooManyLinksError, User
from app.features.accounts.usecases.email_sign_in import finish_email_sign_in, send_sign_in_link
from app.features.accounts.usecases.google_sign_in import finish_google_sign_in
from app.features.accounts.usecases.ports import AccountRepo, Google, SendEmail
from app.features.accounts.usecases.sessions import sign_out

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["auth"])

Accounts = Annotated[AccountRepo, Depends(account_repo)]
Config = Annotated[Settings, Depends(settings)]


def signed_in(config: Settings, token: str, next_path: str) -> RedirectResponse:
    response = RedirectResponse(config.app_url + next_path, status_code=303)
    set_session(response, token, config.secure_cookies)
    return response


def sign_in_failed(config: Settings, next_path: str, reason: str) -> RedirectResponse:
    """Back to the page that asked, with ?signin=failed so it can say so."""
    separator = "&" if "?" in next_path else "?"
    return RedirectResponse(
        f"{config.app_url}{next_path}{separator}signin={reason}", status_code=303
    )


@router.get("/google/start")
async def google_start(
    config: Config, client: Annotated[Google | None, Depends(google)], next: str = "/"
):
    if client is None:
        raise HTTPException(status_code=503, detail="Google sign-in isn't set up on this server.")
    state = new_token()
    response = RedirectResponse(client.sign_in_url(state), status_code=303)
    response.set_cookie(
        STATE_COOKIE,
        f"{state} {safe_next(next)}",
        max_age=600,
        httponly=True,
        samesite="lax",
        secure=config.secure_cookies,
        path="/auth/google",
    )
    return response


@router.get("/google/callback")
async def google_callback(
    request: Request,
    config: Config,
    accounts: Accounts,
    client: Annotated[Google | None, Depends(google)],
    code: str = "",
    state: str = "",
):
    saved_state, _, next_path = request.cookies.get(STATE_COOKIE, "").partition(" ")
    next_path = safe_next(next_path)
    if client is None or not code or not saved_state or state != saved_state:
        return sign_in_failed(config, next_path, "failed")
    try:
        token = await finish_google_sign_in(accounts, client, code, datetime.now(UTC))
    except SignInFailedError as error:
        logger.warning("Google sign-in failed: %s", error)
        return sign_in_failed(config, next_path, "failed")
    response = signed_in(config, token, next_path)
    response.delete_cookie(STATE_COOKIE, path="/auth/google")
    return response


@router.post("/email", status_code=202)
async def email_start(
    body: EmailSignInRequest,
    config: Config,
    accounts: Accounts,
    send: Annotated[SendEmail, Depends(email_sender)],
) -> dict:
    next_path = safe_next(body.next)

    def link_for(token: str) -> str:
        return (
            f"{config.api_url}/auth/email/verify?{urlencode({'token': token, 'next': next_path})}"
        )

    try:
        await send_sign_in_link(accounts, send, body.email, link_for, datetime.now(UTC))
    except InvalidEmailError as error:
        raise HTTPException(status_code=422, detail=str(error)) from None
    except TooManyLinksError:
        raise HTTPException(
            status_code=429, detail="Too many sign-in emails. Try again in an hour."
        ) from None
    except EmailError:
        logger.exception("Could not send a sign-in email")
        raise HTTPException(
            status_code=503, detail="Couldn't send the email. Please try again."
        ) from None
    return {"sent": True}


@router.get("/email/verify")
async def email_verify(config: Config, accounts: Accounts, token: str = "", next: str = "/"):
    next_path = safe_next(next)
    try:
        session = await finish_email_sign_in(accounts, token, datetime.now(UTC))
    except SignInFailedError:
        return sign_in_failed(config, next_path, "expired")
    return signed_in(config, session, next_path)


@router.get("/me", response_model=UserResponse)
async def me(user: Annotated[User, Depends(require_user)]) -> UserResponse:
    return UserResponse(**asdict(user))


@router.post("/logout", status_code=204)
async def logout(request: Request, accounts: Accounts) -> Response:
    await sign_out(accounts, session_token(request))
    response = Response(status_code=204)
    clear_session(response)
    return response
