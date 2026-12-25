"""The job queue on Postgres (the jobs table from migration 0001).

Every method is one short transaction, so no lock is held while a job runs.
Only a running job can be finished, retried or failed: a late update from a
worker that was given up on can't undo what happened since.
"""

import json
import uuid
from typing import Any

from sqlalchemy import Row, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.worker.domain.job import Job
from app.worker.domain.job_status import JobStatus


class SqlJobRepo:
    """Implements usecases/ports.py JobRepo."""

    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self.sessions = sessions

    async def add(self, kind: str, agent_id: uuid.UUID | None, payload: dict[str, Any]) -> int:
        async with self.sessions.begin() as session:
            # The unique index jobs_one_active_per_agent_idx allows one queued or
            # running job per agent and kind; DO NOTHING when there is one already.
            new_id = await session.scalar(
                text("""
                    INSERT INTO jobs (kind, agent_id, payload)
                    VALUES (:kind, :agent_id, CAST(:payload AS jsonb))
                    ON CONFLICT (agent_id, kind) WHERE status IN ('queued', 'running')
                    DO NOTHING
                    RETURNING id
                """),
                {"kind": kind, "agent_id": agent_id, "payload": json.dumps(payload)},
            )
            if new_id is not None:
                return new_id

            active_id = await session.scalar(
                text("""
                    SELECT id FROM jobs
                    WHERE agent_id = :agent_id AND kind = :kind
                      AND status IN ('queued', 'running')
                """),
                {"kind": kind, "agent_id": agent_id},
            )
        if active_id is None:
            # The active job finished between the two statements; very rare.
            raise RuntimeError(f"Could not queue a {kind} job; try again")
        return active_id

    async def claim_next(self, worker_id: str) -> Job | None:
        # FOR UPDATE SKIP LOCKED: when two workers ask at the same moment, each
        # skips the row the other is claiming, so no job is ever given out twice.
        async with self.sessions.begin() as session:
            result = await session.execute(
                text("""
                    UPDATE jobs
                    SET status = 'running',
                        attempts = attempts + 1,
                        locked_by = :worker_id,
                        heartbeat_at = now(),
                        started_at = now()
                    WHERE id = (
                        SELECT id FROM jobs
                        WHERE status = 'queued' AND run_after <= now()
                        ORDER BY run_after, id
                        LIMIT 1
                        FOR UPDATE SKIP LOCKED
                    )
                    RETURNING id, kind, agent_id, payload, attempts, max_attempts
                """),
                {"worker_id": worker_id},
            )
            row = result.one_or_none()
        return to_job(row) if row else None

    async def heartbeat(self, job_id: int) -> None:
        async with self.sessions.begin() as session:
            await session.execute(
                text("UPDATE jobs SET heartbeat_at = now() WHERE id = :id AND status = 'running'"),
                {"id": job_id},
            )

    async def mark_done(self, job_id: int) -> None:
        async with self.sessions.begin() as session:
            await session.execute(
                text("""
                    UPDATE jobs
                    SET status = 'done', finished_at = now(), locked_by = NULL
                    WHERE id = :id AND status = 'running'
                """),
                {"id": job_id},
            )

    async def retry_later(self, job_id: int, delay_seconds: int, error: str) -> None:
        async with self.sessions.begin() as session:
            await session.execute(
                text("""
                    UPDATE jobs
                    SET status = 'queued',
                        run_after = now() + :delay_seconds * interval '1 second',
                        error = :error,
                        locked_by = NULL,
                        heartbeat_at = NULL
                    WHERE id = :id AND status = 'running'
                """),
                {"id": job_id, "delay_seconds": delay_seconds, "error": error},
            )

    async def mark_failed(self, job_id: int, error: str) -> None:
        async with self.sessions.begin() as session:
            await session.execute(
                text("""
                    UPDATE jobs
                    SET status = 'failed', error = :error, finished_at = now(), locked_by = NULL
                    WHERE id = :id AND status = 'running'
                """),
                {"id": job_id, "error": error},
            )

    async def find_stale(self, older_than_seconds: int) -> list[Job]:
        async with self.sessions.begin() as session:
            result = await session.execute(
                text("""
                    SELECT id, kind, agent_id, payload, attempts, max_attempts
                    FROM jobs
                    WHERE status = 'running'
                      AND heartbeat_at < now() - :older_than_seconds * interval '1 second'
                    ORDER BY id
                """),
                {"older_than_seconds": older_than_seconds},
            )
            rows = result.all()
        return [to_job(row) for row in rows]

    async def save_progress(self, job_id: int, progress: dict[str, Any]) -> None:
        async with self.sessions.begin() as session:
            await session.execute(
                text("""
                    UPDATE jobs SET progress = CAST(:progress AS jsonb)
                    WHERE id = :id AND status = 'running'
                """),
                {"id": job_id, "progress": json.dumps(progress)},
            )

    async def find(self, job_id: int) -> JobStatus | None:
        async with self.sessions() as session:
            result = await session.execute(
                text("""
                    SELECT id, kind, agent_id, status, attempts, progress, error,
                           created_at, started_at, finished_at
                    FROM jobs WHERE id = :id
                """),
                {"id": job_id},
            )
            row = result.one_or_none()
        if row is None:
            return None
        return JobStatus(**row._asdict())


def to_job(row: Row) -> Job:
    return Job(
        id=row.id,
        kind=row.kind,
        agent_id=row.agent_id,
        payload=row.payload,
        attempts=row.attempts,
        max_attempts=row.max_attempts,
    )
