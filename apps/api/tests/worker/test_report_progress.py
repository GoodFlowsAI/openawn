import pytest
from sqlalchemy.orm import Session

from app.worker.repo.job_repo import SqlJobRepo
from app.worker.usecases.report_progress import report_progress
from tests.database.factories import make_agent
from tests.worker.fake_job_repo import FakeJobRepo


@pytest.mark.anyio
async def test_progress_is_saved_while_running_with_the_fake() -> None:
    jobs = FakeJobRepo()
    job_id = await jobs.add("crawl_site", None, {})
    await report_progress(jobs, job_id, {"stage": "importing"})
    assert jobs.jobs[job_id].progress == {}  # not running yet: ignored
    await jobs.claim_next("worker-1")
    await report_progress(jobs, job_id, {"stage": "importing", "pages_done": 3})
    assert jobs.jobs[job_id].progress == {"stage": "importing", "pages_done": 3}


@pytest.mark.anyio
async def test_progress_is_saved_while_running_on_postgres(
    job_repo: SqlJobRepo, db: Session
) -> None:
    agent = make_agent(db)
    db.commit()
    job_id = await job_repo.add("crawl_site", agent.id, {})
    await job_repo.claim_next("worker-1")
    await report_progress(job_repo, job_id, {"stage": "importing", "pages_done": 37})
    status = await job_repo.find(job_id)
    assert status is not None
    assert status.progress == {"stage": "importing", "pages_done": 37}

    await job_repo.mark_done(job_id)
    await report_progress(job_repo, job_id, {"stage": "late"})  # after the end: ignored
    status = await job_repo.find(job_id)
    assert status is not None
    assert status.progress == {"stage": "importing", "pages_done": 37}
