"""End of an import: the agent is ready if at least one page was indexed."""

import uuid

from app.features.agents.domain.agent import FAILED, READY
from app.features.agents.usecases.ports import AgentRepo


async def finish_import(agents: AgentRepo, agent_id: uuid.UUID, pages_indexed: int) -> str:
    """Returns the new status: ready, or failed when there is nothing to answer from."""
    status = READY if pages_indexed > 0 else FAILED
    await agents.finish_sync(agent_id, status)
    return status
