"""Customize: the owner changes the name, colour, greeting, position or starters."""

import uuid

from app.features.agents.domain.agent import Agent
from app.features.agents.domain.agent_settings import SettingsChange, clean_change
from app.features.agents.usecases.get_agent import get_agent
from app.features.agents.usecases.ports import AgentRepo


async def change_settings(agents: AgentRepo, agent_id: uuid.UUID, change: SettingsChange) -> Agent:
    """Raises InvalidSettingsError for a bad field; nothing changes then."""
    await agents.update_settings(agent_id, clean_change(change))
    return await get_agent(agents, agent_id)
