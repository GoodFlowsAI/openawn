"""Add to your site, card 3: email the line to the owner's developer."""

import re
from collections.abc import Awaitable, Callable
from urllib.parse import urlsplit

from app.features.agents.domain.agent import Agent
from app.features.agents.domain.install import install_email, install_snippet

SendEmail = Callable[[str, str, str], Awaitable[None]]  # (to, subject, text)


class InvalidEmailError(ValueError):
    pass


async def send_install_code(
    send_email: SendEmail, agent: Agent, to: str, widget_url: str, api_url: str
) -> None:
    to = to.strip()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", to):
        raise InvalidEmailError("That doesn't look like an email address.")
    host = (urlsplit(agent.site_url).hostname or agent.site_url).removeprefix("www.")
    subject, text = install_email(
        agent.name or host, host, install_snippet(widget_url, api_url, agent.id)
    )
    await send_email(to, subject, text)
