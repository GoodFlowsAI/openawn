"""Hand slow work to the worker. Features call this, then return the job id."""

import uuid
from typing import Any

from app.worker.usecases.ports import JobRepo


async def enqueue_job(
    jobs: JobRepo,
    kind: str,
    agent_id: uuid.UUID | None = None,
    payload: dict[str, Any] | None = None,
) -> int:
    """Queue a job and return its id.

    An agent never has two active jobs of one kind: asking again while one is
    queued or running returns that job's id (for example a double-clicked re-sync).
    """
    return await jobs.add(kind, agent_id, payload or {})
