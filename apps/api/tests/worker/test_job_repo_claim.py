"""Claiming jobs on real Postgres: the part of the queue that must never double up."""

import asyncio

import pytest
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from app.worker.repo.job_repo import SqlJobRepo
from tests.worker.job_rows import read_job

pytestmark = pytest.mark.anyio


async def test_claim_takes_the_oldest_job_and_marks_it_running(
    job_repo: SqlJobRepo, db: Session
) -> None:
    first = await job_repo.add("crawl_site", None, {"url": "https://example.com"})
    await job_repo.add("crawl_site", None, {})

    job = await job_repo.claim_next("worker-1")

    assert job is not None
    assert job.id == first
    assert job.attempts == 1
    assert job.payload == {"url": "https://example.com"}
    row = read_job(db, first)
    assert row["status"] == "running"
    assert row["locked_by"] == "worker-1"
    assert row["heartbeat_at"] is not None


async def test_claim_returns_none_when_the_queue_is_empty(job_repo: SqlJobRepo) -> None:
    assert await job_repo.claim_next("worker-1") is None


async def test_claim_skips_a_job_that_is_waiting_to_be_retried(job_repo: SqlJobRepo) -> None:
    await job_repo.add("crawl_site", None, {})
    job = await job_repo.claim_next("worker-1")
    await job_repo.retry_later(job.id, 60, "ValueError: site timed out")

    assert await job_repo.claim_next("worker-1") is None


async def test_claim_skips_a_job_another_worker_is_claiming(
    job_repo: SqlJobRepo, engine: Engine
) -> None:
    first = await job_repo.add("crawl_site", None, {})
    second = await job_repo.add("crawl_site", None, {})

    # Another worker is in the middle of claiming the first job: it holds the row lock.
    with engine.connect() as other_worker:
        other_worker.execute(text("SELECT id FROM jobs WHERE id = :id FOR UPDATE"), {"id": first})

        # Without SKIP LOCKED this would wait for the lock; the timeout turns that into a failure.
        job = await asyncio.wait_for(job_repo.claim_next("worker-2"), timeout=5)

    assert job.id == second


async def test_four_workers_claiming_at_once_never_get_the_same_job(
    job_repo: SqlJobRepo,
) -> None:
    job_ids = [await job_repo.add("crawl_site", None, {}) for _ in range(20)]

    async def claim_until_empty(worker_id: str) -> list[int]:
        claimed = []
        while (job := await job_repo.claim_next(worker_id)) is not None:
            claimed.append(job.id)
        return claimed

    per_worker = await asyncio.gather(*(claim_until_empty(f"worker-{n}") for n in range(4)))
    all_claimed = [job_id for claimed in per_worker for job_id in claimed]

    assert sorted(all_claimed) == job_ids
