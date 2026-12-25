"""What GET /jobs/{job_id} returns."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel


class JobStatusResponse(BaseModel):
    id: int
    kind: str
    agent_id: uuid.UUID | None
    status: str  # queued, running, done or failed
    attempts: int
    progress: dict[str, Any]
    error: str | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
