"""Adding and updating jobs on real Postgres."""

import pytest
from sqlalchemy.orm import Session

from app.worker.repo.job_repo import SqlJobRepo
from tests.database.factories import make_agent
from tests.worker.job_rows import read_job, set_last_heartbeat

pytestmark = pytest.mark.anyio


async def test_second_crawl_for_an_agent_returns_the_active_job(
    job_repo: SqlJobRepo, db: Session
) -> None:
    agent = make_agent(db)
    db.commit()

    first = await job_repo.add("crawl_site", agent.id, {})
    second = await job_repo.add("crawl_site", agent.id, {})

    assert second == first


async def test_new_crawl_is_queued_after_the_last_one_finished(
    job_repo: SqlJobRepo, db: Session
) -> None:
    agent = make_agent(db)
    db.commit()
    first = await job_repo.add("crawl_site", agent.id, {})
    await job_repo.claim_next("worker-1")
    await job_repo.mark_done(first)

    second = await job_repo.add("crawl_site", agent.id, {})

    assert second != first


async def test_retry_later_queues_the_job_after_the_delay_with_the_error(
    job_repo: SqlJobRepo, db: Session
) -> None:
    job_id = await job_repo.add("crawl_site", None, {})
    await job_repo.claim_next("worker-1")

    await job_repo.retry_later(job_id, 10, "ValueError: site timed out")

    row = read_job(db, job_id)
    assert row["status"] == "queued"
    assert 8 < row["seconds_until_due"] <= 10
    assert row["error"] == "ValueError: site timed out"
    assert row["locked_by"] is None


async def test_mark_failed_keeps_the_error_and_the_finish_time(
    job_repo: SqlJobRepo, db: Session
) -> None:
    job_id = await job_repo.add("crawl_site", None, {})
    await job_repo.claim_next("worker-1")

    await job_repo.mark_failed(job_id, "ValueError: site timed out")

    row = read_job(db, job_id)
    assert row["status"] == "failed"
    assert row["error"] == "ValueError: site timed out"
    assert row["finished_at"] is not None


async def test_a_finished_job_cannot_be_sent_back_by_a_late_update(
    job_repo: SqlJobRepo, db: Session
) -> None:
    job_id = await job_repo.add("crawl_site", None, {})
    await job_repo.claim_next("worker-1")
    await job_repo.mark_done(job_id)

    await job_repo.retry_later(job_id, 0, "The worker stopped responding")

    assert read_job(db, job_id)["status"] == "done"


async def test_heartbeat_moves_the_last_heartbeat_forward(
    job_repo: SqlJobRepo, db: Session
) -> None:
    job_id = await job_repo.add("crawl_site", None, {})
    await job_repo.claim_next("worker-1")
    set_last_heartbeat(db, job_id, seconds_ago=90)

    await job_repo.heartbeat(job_id)

    assert await job_repo.find_stale(60) == []


async def test_find_stale_returns_only_running_jobs_with_an_old_heartbeat(
    job_repo: SqlJobRepo, db: Session
) -> None:
    stale_id = await job_repo.add("crawl_site", None, {})
    await job_repo.claim_next("worker-that-died")
    healthy_id = await job_repo.add("crawl_site", None, {})
    await job_repo.claim_next("healthy-worker")
    set_last_heartbeat(db, stale_id, seconds_ago=180)

    stale = await job_repo.find_stale(120)

    assert [job.id for job in stale] == [stale_id]
    assert read_job(db, healthy_id)["status"] == "running"
