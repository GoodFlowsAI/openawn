"""When a failed job is tried again, and when a running job counts as abandoned."""

from app.worker.domain.job import Job

FIRST_RETRY_DELAY_SECONDS = 10
LATER_RETRY_DELAY_SECONDS = 60

# A running job sends a heartbeat this often...
HEARTBEAT_EVERY_SECONDS = 30
# ...so a job with no heartbeat for this long belongs to a worker that died.
STALE_AFTER_SECONDS = 120


def should_retry(job: Job) -> bool:
    """A job is tried again until it has used all its attempts (3 by default)."""
    return job.attempts < job.max_attempts


def retry_delay_seconds(job: Job) -> int:
    """Wait 10 s after the first failed attempt, 60 s after any later one."""
    if job.attempts <= 1:
        return FIRST_RETRY_DELAY_SECONDS
    return LATER_RETRY_DELAY_SECONDS
