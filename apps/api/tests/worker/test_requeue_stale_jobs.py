"""requeue_stale_jobs with the in-memory queue: jobs of a worker that died."""

from dataclasses import replace

import pytest

from app.worker.usecases.enqueue_job import enqueue_job
from app.worker.usecases.requeue_stale_jobs import requeue_stale_jobs
from tests.worker.fake_job_repo import FakeJobRepo

pytestmark = pytest.mark.anyio


async def start_job_then_lose_its_worker(jobs: FakeJobRepo) -> int:
    job_id = await enqueue_job(jobs, "crawl_site")
    await jobs.claim_next("worker-that-dies")
    jobs.jobs[job_id].stale = True
    return job_id


async def test_stale_job_is_queued_again() -> None:
    jobs = FakeJobRepo()
    job_id = await start_job_then_lose_its_worker(jobs)

    assert await requeue_stale_jobs(jobs) == 1
    assert jobs.jobs[job_id].status == "queued"
    assert jobs.jobs[job_id].error == "The worker stopped responding (no heartbeat for 120 s)"


async def test_stale_job_on_its_last_attempt_is_marked_failed() -> None:
    jobs = FakeJobRepo()
    job_id = await start_job_then_lose_its_worker(jobs)
    # Pretend this was its third and last attempt.
    jobs.jobs[job_id].job = replace(jobs.jobs[job_id].job, attempts=3)

    await requeue_stale_jobs(jobs)

    assert jobs.jobs[job_id].status == "failed"


async def test_running_job_with_a_recent_heartbeat_is_left_alone() -> None:
    jobs = FakeJobRepo()
    job_id = await enqueue_job(jobs, "crawl_site")
    await jobs.claim_next("healthy-worker")

    assert await requeue_stale_jobs(jobs) == 0
    assert jobs.jobs[job_id].status == "running"
