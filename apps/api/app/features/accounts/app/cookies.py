"""The sign-in cookie: HttpOnly (page scripts can't read it), SameSite=Lax."""

from fastapi import Request, Response

from app.features.accounts.domain.tokens import SESSION_DAYS

SESSION_COOKIE = "openawn_session"
STATE_COOKIE = "openawn_google_state"  # Google sign-in: our state and where to go after


def session_token(request: Request) -> str | None:
    return request.cookies.get(SESSION_COOKIE)


def set_session(response: Response, token: str, secure: bool) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=SESSION_DAYS * 86400,
        httponly=True,
        samesite="lax",
        secure=secure,
    )


def clear_session(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE)
