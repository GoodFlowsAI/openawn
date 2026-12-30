"""The widget's name, colour and greeting, for one agent."""

import uuid

from app.features.chat.domain.chat_agent import UnknownAgentError
from app.features.chat.domain.widget_settings import WidgetSettings, default_settings
from app.features.chat.usecases.ports import ChatAgents


async def get_widget_settings(
    agent_id: uuid.UUID, agents: ChatAgents, page_host: str | None = None
) -> WidgetSettings:
    """Also notes where the widget was loaded, which is how an agent goes live."""
    agent = await agents.get(agent_id)
    if agent is None:
        raise UnknownAgentError(agent_id)
    if page_host and not agent.live:
        await agents.seen_on(agent_id, page_host)
    return default_settings(agent)
