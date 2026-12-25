"""Give back the jobs of a worker that died, so another worker picks them up."""

import logging

from app.worker.domain.retry_policy import STALE_AFTER_SECONDS
from app.worker.usecases.ports import JobRepo
from app.worker.usecases.record_failure import record_failure

logger = logging.getLogger(__name__)


async def requeue_stale_jobs(jobs: JobRepo) -> int:
    """Find running jobs with no heartbeat for 2 minutes; returns how many there were.

    Each counts as a failed attempt: it is tried again, or marked failed if it
    has no attempts left.
    """
    stale_jobs = await jobs.find_stale(STALE_AFTER_SECONDS)
    for job in stale_jobs:
        logger.warning("Job %s (%s): no heartbeat for %s s", job.id, job.kind, STALE_AFTER_SECONDS)
        error = f"The worker stopped responding (no heartbeat for {STALE_AFTER_SECONDS} s)"
        await record_failure(jobs, job, error)
    return len(stale_jobs)
