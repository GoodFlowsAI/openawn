"""Look up a job for the progress screen."""

from app.worker.domain.job_status import JobNotFoundError, JobStatus
from app.worker.usecases.ports import JobRepo


async def get_job_status(jobs: JobRepo, job_id: int) -> JobStatus:
    status = await jobs.find(job_id)
    if status is None:
        raise JobNotFoundError(job_id)
    return status
