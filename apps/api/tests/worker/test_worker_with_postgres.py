"""The use cases and the real queue together: one job from queued to finished."""

import pytest
from sqlalchemy.orm import Session

from app.worker.domain.job import Job
from app.worker.repo.job_repo import SqlJobRepo
from app.worker.usecases.enqueue_job import enqueue_job
from app.worker.usecases.requeue_stale_jobs import requeue_stale_jobs
from app.worker.usecases.run_next_job import run_next_job
from tests.worker.job_rows import read_job, set_last_heartbeat

pytestmark = pytest.mark.anyio


async def test_job_runs_and_ends_done(job_repo: SqlJobRepo, db: Session) -> None:
    job_id = await enqueue_job(job_repo, "crawl_site", payload={"url": "https://example.com"})
    seen: list[dict] = []

    async def crawl(job: Job) -> None:
        seen.append(job.payload)

    await run_next_job(job_repo, {"crawl_site": crawl}, "worker-1")

    assert seen == [{"url": "https://example.com"}]
    assert read_job(db, job_id)["status"] == "done"


async def test_failing_job_waits_10_seconds_before_its_second_attempt(
    job_repo: SqlJobRepo, db: Session
) -> None:
    job_id = await enqueue_job(job_repo, "crawl_site")

    async def crawl(job: Job) -> None:
        raise ValueError("site timed out")

    await run_next_job(job_repo, {"crawl_site": crawl}, "worker-1")

    row = read_job(db, job_id)
    assert row["status"] == "queued"
    assert row["attempts"] == 1
    assert 8 < row["seconds_until_due"] <= 10
    assert row["error"] == "ValueError: site timed out"


async def test_job_of_a_dead_worker_is_queued_again(job_repo: SqlJobRepo, db: Session) -> None:
    job_id = await enqueue_job(job_repo, "crawl_site")
    await job_repo.claim_next("worker-that-died")
    set_last_heartbeat(db, job_id, seconds_ago=180)

    assert await requeue_stale_jobs(job_repo) == 1
    row = read_job(db, job_id)
    assert row["status"] == "queued"
    assert row["error"] == "The worker stopped responding (no heartbeat for 120 s)"
