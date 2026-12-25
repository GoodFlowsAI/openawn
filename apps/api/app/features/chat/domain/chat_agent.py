"""What the chat needs to know about an agent."""

import uuid
from dataclasses import dataclass
from urllib.parse import urlsplit


@dataclass(frozen=True)
class ChatAgent:
    id: uuid.UUID
    name: str | None  # None until the import names it, or the owner does
    site_url: str
    color: str | None = None  # None: DEFAULT_COLOR
    greeting: str | None = None  # None: the default greeting
    position: str = "right"
    starter_questions: tuple[str, ...] = ()
    live: bool = False  # the widget has been seen on the agent's own site

    @property
    def site_host(self) -> str:
        """example.com, for "Answers from example.com"."""
        host = urlsplit(self.site_url).hostname or self.site_url
        return host.removeprefix("www.")

    @property
    def display_name(self) -> str:
        return self.name or self.site_host


class UnknownAgentError(LookupError):
    pass
