"""run_next_job with the in-memory queue: what happens after success and failure."""

import asyncio

import pytest

from app.worker.domain.job import Job
from app.worker.usecases.enqueue_job import enqueue_job
from app.worker.usecases.run_next_job import run_next_job
from tests.worker.fake_job_repo import FakeJobRepo

pytestmark = pytest.mark.anyio


async def succeed(job: Job) -> None:
    pass


async def fail(job: Job) -> None:
    raise ValueError("site timed out")


async def test_returns_false_when_no_job_is_waiting() -> None:
    assert await run_next_job(FakeJobRepo(), {}, "worker-1") is False


async def test_successful_job_is_marked_done() -> None:
    jobs = FakeJobRepo()
    job_id = await enqueue_job(jobs, "crawl_site")
    handled: list[Job] = []

    async def remember(job: Job) -> None:
        handled.append(job)

    assert await run_next_job(jobs, {"crawl_site": remember}, "worker-1") is True
    assert jobs.jobs[job_id].status == "done"
    assert [job.id for job in handled] == [job_id]


async def test_failed_job_is_queued_again_after_10_seconds_with_the_error() -> None:
    jobs = FakeJobRepo()
    job_id = await enqueue_job(jobs, "crawl_site")

    await run_next_job(jobs, {"crawl_site": fail}, "worker-1")

    assert jobs.jobs[job_id].status == "queued"
    assert jobs.jobs[job_id].delay_seconds == 10
    assert jobs.jobs[job_id].error == "ValueError: site timed out"


async def test_second_failure_waits_60_seconds() -> None:
    jobs = FakeJobRepo()
    job_id = await enqueue_job(jobs, "crawl_site")
    await run_next_job(jobs, {"crawl_site": fail}, "worker-1")
    jobs.make_due(job_id)

    await run_next_job(jobs, {"crawl_site": fail}, "worker-1")

    assert jobs.jobs[job_id].status == "queued"
    assert jobs.jobs[job_id].delay_seconds == 60


async def test_third_failure_marks_the_job_failed() -> None:
    jobs = FakeJobRepo()
    job_id = await enqueue_job(jobs, "crawl_site")
    for _ in range(3):
        jobs.make_due(job_id)
        await run_next_job(jobs, {"crawl_site": fail}, "worker-1")

    assert jobs.jobs[job_id].status == "failed"
    assert jobs.jobs[job_id].job.attempts == 3
    assert jobs.jobs[job_id].error == "ValueError: site timed out"


async def test_job_of_an_unknown_kind_counts_as_a_failed_attempt() -> None:
    jobs = FakeJobRepo()
    job_id = await enqueue_job(jobs, "send_lead_email")

    await run_next_job(jobs, {"crawl_site": succeed}, "worker-1")

    assert jobs.jobs[job_id].status == "queued"
    assert jobs.jobs[job_id].error == "No handler for job kind 'send_lead_email'"


async def test_heartbeats_are_sent_while_the_job_runs_and_stop_after() -> None:
    jobs = FakeJobRepo()
    job_id = await enqueue_job(jobs, "crawl_site")

    async def slow(job: Job) -> None:
        await asyncio.sleep(0.05)

    await run_next_job(jobs, {"crawl_site": slow}, "worker-1", heartbeat_every=0.01)
    heartbeats_while_running = jobs.jobs[job_id].heartbeats
    await asyncio.sleep(0.05)

    assert heartbeats_while_running >= 2
    assert jobs.jobs[job_id].heartbeats == heartbeats_while_running
