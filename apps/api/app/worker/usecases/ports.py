"""What the worker's use cases need from outside, written as interfaces.

repo/job_repo.py implements JobRepo on Postgres; the tests use an in-memory fake.
"""

import uuid
from collections.abc import Awaitable, Callable
from typing import Any, Protocol

from app.worker.domain.job import Job
from app.worker.domain.job_status import JobStatus

# Runs one kind of job, for example the crawl. Raising an error means the attempt failed.
Handler = Callable[[Job], Awaitable[None]]


class JobRepo(Protocol):
    async def add(self, kind: str, agent_id: uuid.UUID | None, payload: dict[str, Any]) -> int:
        """Queue a job and return its id.

        If the agent already has a queued or running job of this kind, return that job's id.
        """

    async def claim_next(self, worker_id: str) -> Job | None:
        """Take the oldest queued job that is due, mark it running, and return it."""

    async def heartbeat(self, job_id: int) -> None:
        """Record that a running job is still alive."""

    async def mark_done(self, job_id: int) -> None:
        """A running job finished."""

    async def retry_later(self, job_id: int, delay_seconds: int, error: str) -> None:
        """A running job failed: queue it again after the delay, keeping the error."""

    async def mark_failed(self, job_id: int, error: str) -> None:
        """A running job failed for the last time."""

    async def find_stale(self, older_than_seconds: int) -> list[Job]:
        """Running jobs whose last heartbeat is older than this."""

    async def save_progress(self, job_id: int, progress: dict[str, Any]) -> None:
        """Replace a running job's progress. Ignored once the job is no longer running."""

    async def find(self, job_id: int) -> JobStatus | None:
        """The job's status, progress and error, or None if there is no such job."""
