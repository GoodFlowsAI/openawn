"""The worker's loops: take jobs, and give back the jobs of dead workers."""

import asyncio
import contextlib
import logging
from collections.abc import Mapping

from app.worker.usecases.ports import Handler, JobRepo
from app.worker.usecases.requeue_stale_jobs import requeue_stale_jobs
from app.worker.usecases.run_next_job import run_next_job

logger = logging.getLogger(__name__)

# How long to wait before asking again when the queue is empty. Polling, because
# LISTEN/NOTIFY does not work through Neon's pooled connections.
POLL_EVERY_SECONDS = 1.0
# Jobs one worker runs at the same time.
CONCURRENCY = 2
STALE_CHECK_EVERY_SECONDS = 30.0


async def run_worker(
    jobs: JobRepo,
    handlers: Mapping[str, Handler],
    worker_id: str,
    stop: asyncio.Event,
    poll_every: float = POLL_EVERY_SECONDS,
    concurrency: int = CONCURRENCY,
    stale_check_every: float = STALE_CHECK_EVERY_SECONDS,
) -> None:
    """Run until `stop` is set. A job already running is allowed to finish."""
    loops = [
        take_jobs(jobs, handlers, f"{worker_id}/{number}", stop, poll_every)
        for number in range(1, concurrency + 1)
    ]
    loops.append(requeue_stale_regularly(jobs, stop, stale_check_every))
    await asyncio.gather(*loops)


async def take_jobs(
    jobs: JobRepo,
    handlers: Mapping[str, Handler],
    worker_id: str,
    stop: asyncio.Event,
    poll_every: float,
) -> None:
    while not stop.is_set():
        try:
            ran_a_job = await run_next_job(jobs, handlers, worker_id)
        except Exception:
            # For example the database is briefly unreachable: wait, then try again.
            logger.exception("Taking a job failed")
            ran_a_job = False
        if not ran_a_job:
            await wait_or_stop(stop, poll_every)


async def requeue_stale_regularly(jobs: JobRepo, stop: asyncio.Event, every: float) -> None:
    while not stop.is_set():
        try:
            await requeue_stale_jobs(jobs)
        except Exception:
            logger.exception("Checking for stale jobs failed")
        await wait_or_stop(stop, every)


async def wait_or_stop(stop: asyncio.Event, seconds: float) -> None:
    """Sleep, but wake up at once when the worker is told to stop."""
    with contextlib.suppress(TimeoutError):
        await asyncio.wait_for(stop.wait(), timeout=seconds)
