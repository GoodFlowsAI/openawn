from app.worker.domain.job import Job
from app.worker.domain.retry_policy import retry_delay_seconds, should_retry


def job_after(attempts: int) -> Job:
    return Job(
        id=1, kind="crawl_site", agent_id=None, payload={}, attempts=attempts, max_attempts=3
    )


def test_first_failure_waits_10_seconds() -> None:
    assert retry_delay_seconds(job_after(attempts=1)) == 10


def test_second_failure_waits_60_seconds() -> None:
    assert retry_delay_seconds(job_after(attempts=2)) == 60


def test_job_is_retried_until_its_attempts_are_used() -> None:
    assert should_retry(job_after(attempts=1))
    assert should_retry(job_after(attempts=2))
    assert not should_retry(job_after(attempts=3))
