"""Name a new agent after its website, unless the owner already named it."""

import uuid

from app.features.agents.usecases.ports import AgentRepo

MAX_NAME_LENGTH = 80


async def name_agent(agents: AgentRepo, agent_id: uuid.UUID, name: str) -> None:
    name = " ".join(name.split())[:MAX_NAME_LENGTH].strip()
    if name:
        await agents.set_name_if_empty(agent_id, name)
