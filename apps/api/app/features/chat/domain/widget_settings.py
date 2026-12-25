"""What the widget shows before the first question: name, colour, greeting.

Until the owner can change them (agent settings, later), they are set from the site.
"""

from dataclasses import dataclass

from app.features.chat.domain.chat_agent import ChatAgent

# OpenAwn lime, until the colour is picked from the site's logo.
DEFAULT_COLOR = "#C8F051"


@dataclass(frozen=True)
class WidgetSettings:
    name: str
    site_host: str
    greeting: str
    color: str


def default_settings(agent: ChatAgent) -> WidgetSettings:
    return WidgetSettings(
        name=agent.display_name,
        site_host=agent.site_host,
        greeting=f"Hi! Ask me anything about {agent.display_name}.",
        color=DEFAULT_COLOR,
    )
