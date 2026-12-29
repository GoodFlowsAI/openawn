"""Tell the queue that a job is still alive while its handler runs."""

import asyncio
import logging

from app.worker.usecases.ports import JobRepo

logger = logging.getLogger(__name__)


async def send_heartbeats(jobs: JobRepo, job_id: int, every_seconds: float) -> None:
    """Runs until cancelled. A failed heartbeat is logged, not fatal: the next one may work."""
    while True:
        await asyncio.sleep(every_seconds)
        try:
            await jobs.heartbeat(job_id)
        except Exception:
            logger.exception("Heartbeat for job %s failed", job_id)
