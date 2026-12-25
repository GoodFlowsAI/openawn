"""What the widget shows before the first question: name, colour, greeting, side.

The owner sets them on Customize; until then they come from the site.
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
    position: str
    starter_questions: tuple[str, ...]


def default_settings(agent: ChatAgent) -> WidgetSettings:
    return WidgetSettings(
        name=agent.display_name,
        site_host=agent.site_host,
        greeting=agent.greeting or f"Hi! Ask me anything about {agent.display_name}.",
        color=agent.color or DEFAULT_COLOR,
        position=agent.position,
        starter_questions=agent.starter_questions,
    )
