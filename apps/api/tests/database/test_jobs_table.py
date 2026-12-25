import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from tests.database.factories import make_agent, make_job


def test_new_job_is_queued_with_three_attempts_allowed(db: Session) -> None:
    job = make_job(db, make_agent(db))

    assert job.status == "queued"
    assert job.attempts == 0
    assert job.max_attempts == 3
    assert job.payload == {}
    assert job.progress == {}


def test_second_crawl_while_one_is_queued_is_refused(db: Session) -> None:
    agent = make_agent(db)
    make_job(db, agent, status="queued")

    with pytest.raises(IntegrityError):
        make_job(db, agent, status="queued")


def test_second_crawl_while_one_is_running_is_refused(db: Session) -> None:
    agent = make_agent(db)
    make_job(db, agent, status="running")

    with pytest.raises(IntegrityError):
        make_job(db, agent, status="queued")


def test_new_crawl_is_allowed_after_the_last_one_finished(db: Session) -> None:
    agent = make_agent(db)
    make_job(db, agent, status="done")
    make_job(db, agent, status="failed")

    make_job(db, agent, status="queued")


def test_two_agents_can_crawl_at_the_same_time(db: Session) -> None:
    make_job(db, make_agent(db), status="running")
    make_job(db, make_agent(db), status="running")


def test_jobs_of_different_kinds_can_run_together(db: Session) -> None:
    agent = make_agent(db)
    make_job(db, agent, kind="crawl_site")

    make_job(db, agent, kind="send_lead_email")


def test_unknown_job_status_is_refused(db: Session) -> None:
    with pytest.raises(IntegrityError):
        make_job(db, make_agent(db), status="paused")
