"""Look up one agent."""

import uuid

from app.features.agents.domain.agent import Agent, AgentNotFoundError
from app.features.agents.usecases.ports import AgentRepo


async def get_agent(agents: AgentRepo, agent_id: uuid.UUID) -> Agent:
    agent = await agents.get(agent_id)
    if agent is None:
        raise AgentNotFoundError(agent_id)
    return agent
