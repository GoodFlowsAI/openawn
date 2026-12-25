"""The import's last attempt failed.

A first import (status importing) becomes failed: there is nothing to answer from.
An agent that was ready stays ready: a site that was down during a re-sync
shouldn't switch off a chatbot that still has its pages.
"""

import uuid

from app.features.agents.domain.agent import FAILED, IMPORTING
from app.features.agents.usecases.ports import AgentRepo


async def give_up_import(agents: AgentRepo, agent_id: uuid.UUID) -> None:
    agent = await agents.get(agent_id)
    if agent is not None and agent.status == IMPORTING:
        await agents.set_status(agent_id, FAILED)
