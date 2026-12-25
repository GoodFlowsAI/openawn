"""An in-memory JobRepo for use-case tests: fast, no database.

It follows the same rules as repo/job_repo.py, which is tested on real Postgres.
"""

import uuid
from dataclasses import dataclass, replace
from typing import Any

from app.worker.domain.job import Job


@dataclass
class FakeJob:
    job: Job
    status: str = "queued"
    delay_seconds: int = 0  # retry delay; a job with a delay is not due yet
    error: str | None = None
    heartbeats: int = 0
    stale: bool = False  # tests set this to pretend the worker died


class FakeJobRepo:
    def __init__(self) -> None:
        self.jobs: dict[int, FakeJob] = {}

    async def add(self, kind: str, agent_id: uuid.UUID | None, payload: dict[str, Any]) -> int:
        for fake in self.jobs.values():
            same_agent_and_kind = agent_id is not None and fake.job.agent_id == agent_id
            if (
                same_agent_and_kind
                and fake.job.kind == kind
                and fake.status in ("queued", "running")
            ):
                return fake.job.id
        job_id = len(self.jobs) + 1
        new_job = Job(job_id, kind, agent_id, payload, attempts=0, max_attempts=3)
        self.jobs[job_id] = FakeJob(new_job)
        return job_id

    async def claim_next(self, worker_id: str) -> Job | None:
        for fake in self.jobs.values():
            if fake.status == "queued" and fake.delay_seconds == 0:
                fake.status = "running"
                fake.job = replace(fake.job, attempts=fake.job.attempts + 1)
                return fake.job
        return None

    async def heartbeat(self, job_id: int) -> None:
        self.jobs[job_id].heartbeats += 1

    async def mark_done(self, job_id: int) -> None:
        if self.jobs[job_id].status == "running":
            self.jobs[job_id].status = "done"

    async def retry_later(self, job_id: int, delay_seconds: int, error: str) -> None:
        fake = self.jobs[job_id]
        if fake.status == "running":
            fake.status = "queued"
            fake.delay_seconds = delay_seconds
            fake.error = error

    async def mark_failed(self, job_id: int, error: str) -> None:
        fake = self.jobs[job_id]
        if fake.status == "running":
            fake.status = "failed"
            fake.error = error

    async def find_stale(self, older_than_seconds: int) -> list[Job]:
        return [fake.job for fake in self.jobs.values() if fake.status == "running" and fake.stale]

    # Test helpers, not part of JobRepo

    def make_due(self, job_id: int) -> None:
        """Pretend the retry delay has passed."""
        self.jobs[job_id].delay_seconds = 0
