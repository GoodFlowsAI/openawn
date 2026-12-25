"""Who may manage an agent. An agent starts with no owner: anyone with its link can
try it and set it up (docs/design.md, "no account first"). Once an owner saves it
at install, only they can."""

import uuid

from app.features.agents.domain.agent import Agent, AgentAccessError, AgentOwnedError
from app.features.agents.usecases.get_agent import get_agent
from app.features.agents.usecases.ports import AgentRepo


async def agent_to_manage(
    agents: AgentRepo, agent_id: uuid.UUID, user_id: uuid.UUID | None
) -> Agent:
    """Raises AgentNotFoundError, or AgentAccessError if it belongs to someone else."""
    agent = await get_agent(agents, agent_id)
    if agent.owner_id is not None and agent.owner_id != user_id:
        raise AgentAccessError(agent_id)
    return agent


async def claim_agent(agents: AgentRepo, agent_id: uuid.UUID, user_id: uuid.UUID) -> Agent:
    """Save the agent to this account. Raises AgentOwnedError if it is someone else's."""
    await get_agent(agents, agent_id)
    if not await agents.claim(agent_id, user_id):
        raise AgentOwnedError(agent_id)
    return await get_agent(agents, agent_id)


async def agents_of(agents: AgentRepo, user_id: uuid.UUID) -> list[Agent]:
    return await agents.owned_by(user_id)
