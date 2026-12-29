"""Create an agent from a website address and queue the import.

Two short steps, each its own transaction (like the job queue): save the agent,
then queue the crawl_site job. If queueing fails, the agent is marked failed, so
the owner never waits on an import that will never run.
"""

from dataclasses import dataclass

from app.features.agents.domain.agent import FAILED, Agent
from app.features.agents.domain.site_url import normalise_site_url
from app.features.agents.usecases.ports import AgentRepo, CheckUrl
from app.worker.usecases.enqueue_job import enqueue_job
from app.worker.usecases.ports import JobRepo

# The job that fetches, cleans, chunks and embeds the site (features/crawl, M6).
CRAWL_SITE_JOB = "crawl_site"


@dataclass(frozen=True)
class CreatedAgent:
    agent: Agent
    job_id: int


class ImportNotQueuedError(Exception):
    """The agent was saved but its import couldn't be queued; it is marked failed."""


async def create_agent(
    agents: AgentRepo, jobs: JobRepo, check_url: CheckUrl, site_url: str, embedding_model: str
) -> CreatedAgent:
    """Raises InvalidSiteUrl for an address we won't import."""
    url = normalise_site_url(site_url)
    await check_url(url)
    agent = await agents.add(url, embedding_model)
    try:
        job_id = await enqueue_job(jobs, CRAWL_SITE_JOB, agent.id)
    except Exception as error:
        await agents.set_status(agent.id, FAILED)
        raise ImportNotQueuedError(str(error)) from error
    return CreatedAgent(agent, job_id)
