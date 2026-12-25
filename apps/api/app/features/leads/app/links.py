"""The leads feature reaches agents and owners only through those features' use cases."""

import uuid
from urllib.parse import urlsplit

from app.features.accounts.usecases.ports import AccountRepo
from app.features.accounts.usecases.users import get_user
from app.features.agents.domain.agent import AgentNotFoundError
from app.features.agents.usecases.get_agent import get_agent
from app.features.agents.usecases.ports import AgentRepo
from app.features.leads.usecases.ports import LeadAgent
from app.worker.usecases.enqueue_job import enqueue_job
from app.worker.usecases.ports import JobRepo

LEAD_EMAIL_JOB = "lead_email"


class AgentsThroughUsecases:
    """Implements usecases/ports.py LeadAgents."""

    def __init__(self, agents: AgentRepo, accounts: AccountRepo) -> None:
        self.agents = agents
        self.accounts = accounts

    async def get(self, agent_id: uuid.UUID) -> LeadAgent | None:
        try:
            agent = await get_agent(self.agents, agent_id)
        except AgentNotFoundError:
            return None
        host = (urlsplit(agent.site_url).hostname or agent.site_url).removeprefix("www.")
        owner = await get_user(self.accounts, agent.owner_id) if agent.owner_id else None
        return LeadAgent(agent.name or host, host, owner.email if owner else None)


def queue_through_worker(jobs: JobRepo):
    """Implements usecases/ports.py QueueLeadEmail."""

    async def queue(agent_id: uuid.UUID, lead_id: uuid.UUID) -> None:
        await enqueue_job(jobs, LEAD_EMAIL_JOB, agent_id, {"lead_id": str(lead_id)})

    return queue
