import pytest
from sqlalchemy.orm import Session

from app.worker.repo.job_repo import SqlJobRepo
from tests.database.factories import make_agent


@pytest.mark.anyio
async def test_find_shows_status_attempts_and_error(job_repo: SqlJobRepo, db: Session) -> None:
    agent = make_agent(db)
    db.commit()
    job_id = await job_repo.add("crawl_site", agent.id, {})

    queued = await job_repo.find(job_id)
    assert queued is not None
    assert (queued.status, queued.attempts, queued.progress, queued.error) == (
        "queued", 0, {}, None,
    )  # fmt: skip

    await job_repo.claim_next("worker-1")
    await job_repo.retry_later(job_id, 60, "timeout")
    retrying = await job_repo.find(job_id)
    assert retrying is not None
    assert (retrying.status, retrying.attempts, retrying.error) == ("queued", 1, "timeout")
    assert retrying.started_at is not None
    assert retrying.agent_id == agent.id


@pytest.mark.anyio
async def test_find_an_unknown_job(job_repo: SqlJobRepo) -> None:
    assert await job_repo.find(123456) is None
