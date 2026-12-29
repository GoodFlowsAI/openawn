"""The worker loops with the in-memory queue."""

import asyncio

import pytest

from app.worker.app.runner import run_worker
from app.worker.domain.job import Job
from app.worker.usecases.enqueue_job import enqueue_job
from tests.worker.fake_job_repo import FakeJobRepo

pytestmark = pytest.mark.anyio


async def run_until_all_done(jobs: FakeJobRepo, handlers: dict) -> None:
    """Start the worker, wait until no job is queued or running, then stop it."""
    stop = asyncio.Event()
    worker = asyncio.create_task(
        run_worker(jobs, handlers, "worker", stop, poll_every=0.01, stale_check_every=0.01)
    )
    for _ in range(200):
        if all(fake.status in ("done", "failed") for fake in jobs.jobs.values()):
            break
        await asyncio.sleep(0.01)
    stop.set()
    await asyncio.wait_for(worker, timeout=2)


async def test_worker_runs_every_queued_job_then_stops_when_told() -> None:
    jobs = FakeJobRepo()
    for _ in range(3):
        await enqueue_job(jobs, "crawl_site")
    handled: list[int] = []

    async def remember(job: Job) -> None:
        handled.append(job.id)

    await run_until_all_done(jobs, {"crawl_site": remember})

    assert sorted(handled) == [1, 2, 3]


async def test_worker_keeps_going_after_the_database_fails_once() -> None:
    class QueueThatFailsOnce(FakeJobRepo):
        failed = False

        async def claim_next(self, worker_id: str) -> Job | None:
            if not self.failed:
                self.failed = True
                raise ConnectionError("database unreachable")
            return await super().claim_next(worker_id)

    jobs = QueueThatFailsOnce()
    job_id = await enqueue_job(jobs, "crawl_site")

    async def succeed(job: Job) -> None:
        pass

    await run_until_all_done(jobs, {"crawl_site": succeed})

    assert jobs.jobs[job_id].status == "done"
