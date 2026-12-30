"""The widget's name, colour and greeting, for one agent."""

import uuid

from app.features.chat.domain.chat_agent import UnknownAgentError
from app.features.chat.domain.widget_settings import WidgetSettings, default_settings
from app.features.chat.usecases.ports import ChatAgents


async def get_widget_settings(agent_id: uuid.UUID, agents: ChatAgents) -> WidgetSettings:
    agent = await agents.get(agent_id)
    if agent is None:
        raise UnknownAgentError(agent_id)
    return default_settings(agent)
