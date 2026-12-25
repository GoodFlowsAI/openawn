"""The re-sync button: run the import again for an agent.

It is the same crawl_site job as the first import (import_site.py says what a re-run
does). A second click while one is queued or running returns that job.
The agent keeps its status meanwhile, so its chat keeps answering.
"""

import uuid

from app.features.agents.usecases.create_agent import CRAWL_SITE_JOB
from app.features.crawl.domain.agent_site import UnknownAgentError
from app.features.crawl.usecases.ports import Agents
from app.worker.usecases.enqueue_job import enqueue_job
from app.worker.usecases.ports import JobRepo


async def resync_site(agents: Agents, jobs: JobRepo, agent_id: uuid.UUID) -> int:
    """Returns the job id."""
    if await agents.site_of(agent_id) is None:
        raise UnknownAgentError(agent_id)
    return await enqueue_job(jobs, CRAWL_SITE_JOB, agent_id)
