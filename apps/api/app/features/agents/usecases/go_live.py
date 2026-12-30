"""The widget loaded on the agent's own site: the agent is live (once)."""

import uuid
from datetime import datetime

from app.features.agents.domain.agent import AgentNotFoundError
from app.features.agents.domain.live_site import is_on_site
from app.features.agents.usecases.get_agent import get_agent
from app.features.agents.usecases.ports import AgentRepo


async def note_widget_seen(
    agents: AgentRepo, agent_id: uuid.UUID, page_host: str | None, now: datetime
) -> bool:
    """True the first time the widget is seen on the agent's own site."""
    try:
        agent = await get_agent(agents, agent_id)
    except AgentNotFoundError:
        return False
    if agent.live_at is not None or not is_on_site(agent.site_url, page_host):
        return False
    return await agents.set_live(agent_id, now)
