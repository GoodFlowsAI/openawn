"""Take the next job from the queue, run it, and record how it went."""

import asyncio
import logging
from collections.abc import Mapping

from app.worker.domain.retry_policy import HEARTBEAT_EVERY_SECONDS
from app.worker.usecases.heartbeats import send_heartbeats
from app.worker.usecases.ports import Handler, JobRepo
from app.worker.usecases.record_failure import record_failure

logger = logging.getLogger(__name__)


async def run_next_job(
    jobs: JobRepo,
    handlers: Mapping[str, Handler],
    worker_id: str,
    heartbeat_every: float = HEARTBEAT_EVERY_SECONDS,
) -> bool:
    """Run the next due job. Returns False when no job was waiting."""
    job = await jobs.claim_next(worker_id)
    if job is None:
        return False

    handler = handlers.get(job.kind)
    if handler is None:
        # Counts as a failed attempt, not a final failure: during a deploy an
        # older worker may not know a new kind yet, and a newer one will.
        await record_failure(jobs, job, f"No handler for job kind {job.kind!r}")
        return True

    logger.info("Job %s (%s): attempt %s of %s", job.id, job.kind, job.attempts, job.max_attempts)
    heartbeat = asyncio.create_task(send_heartbeats(jobs, job.id, heartbeat_every))
    try:
        await handler(job)
    except Exception as error:
        logger.exception("Job %s (%s) failed", job.id, job.kind)
        await record_failure(jobs, job, f"{type(error).__name__}: {error}")
    else:
        logger.info("Job %s (%s) done", job.id, job.kind)
        await jobs.mark_done(job.id)
    finally:
        heartbeat.cancel()
    return True
