"""What happens to a job after a failed attempt."""

from app.worker.domain.job import Job
from app.worker.domain.retry_policy import retry_delay_seconds, should_retry
from app.worker.usecases.ports import JobRepo

MAX_ERROR_LENGTH = 2000


async def record_failure(jobs: JobRepo, job: Job, error: str) -> None:
    """Queue the job again after a short wait, or mark it failed if no attempts are left."""
    error = error[:MAX_ERROR_LENGTH]
    if should_retry(job):
        await jobs.retry_later(job.id, retry_delay_seconds(job), error)
    else:
        await jobs.mark_failed(job.id, error)
