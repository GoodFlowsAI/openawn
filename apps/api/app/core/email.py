"""Sending email through Resend (lead alerts, sign-in links, install emails).

With no RESEND_API_KEY, as in local development, the email is written to the log
instead, so sign-in links can still be followed from `docker compose logs api`.
"""

import logging

import httpx2

from app.core.config import Settings

logger = logging.getLogger(__name__)
RESEND_URL = "https://api.resend.com/emails"


class EmailError(Exception):
    pass


async def send_email(settings: Settings, to: str, subject: str, text: str) -> None:
    if not settings.resend_api_key:
        logger.warning(
            "Email not sent (no RESEND_API_KEY). To: %s. Subject: %s\n%s", to, subject, text
        )
        return
    async with httpx2.AsyncClient(timeout=10) as client:
        response = await client.post(
            RESEND_URL,
            headers={"Authorization": f"Bearer {settings.resend_api_key}"},
            json={"from": settings.email_from, "to": [to], "subject": subject, "text": text},
        )
    if response.status_code >= 300:
        raise EmailError(f"Resend answered {response.status_code}: {response.text[:200]}")
