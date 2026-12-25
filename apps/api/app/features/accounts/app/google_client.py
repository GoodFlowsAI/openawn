"""Google sign-in (OAuth 2.0 authorization code flow), over plain HTTP.

The owner is sent to Google, comes back to /auth/google/callback with a code, and we
swap the code for their email at Google's token and userinfo endpoints.
"""

from urllib.parse import urlencode

import httpx2

from app.features.accounts.domain.user import GoogleProfile, SignInFailedError

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"


class GoogleOAuth:
    """Implements usecases/ports.py Google."""

    def __init__(self, client_id: str, client_secret: str, redirect_uri: str) -> None:
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri

    def sign_in_url(self, state: str) -> str:
        query = {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "prompt": "select_account",
        }
        return f"{AUTH_URL}?{urlencode(query)}"

    async def profile(self, code: str) -> GoogleProfile:
        async with httpx2.AsyncClient(timeout=10) as client:
            tokens = await client.post(
                TOKEN_URL,
                data={
                    "code": code,
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "redirect_uri": self.redirect_uri,
                    "grant_type": "authorization_code",
                },
            )
            if tokens.status_code != 200:
                raise SignInFailedError(f"Google refused the sign-in code ({tokens.status_code}).")
            access_token = tokens.json()["access_token"]
            info = await client.get(
                USERINFO_URL, headers={"Authorization": f"Bearer {access_token}"}
            )
            if info.status_code != 200:
                raise SignInFailedError(f"Google didn't share the profile ({info.status_code}).")
        body = info.json()
        return GoogleProfile(body["email"], bool(body.get("email_verified")), body.get("name"))
