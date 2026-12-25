"""What the owner's screen sees of a job: where it is and what went wrong."""

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class JobStatus:
    id: int
    kind: str
    agent_id: uuid.UUID | None
    status: str  # queued, running, done or failed
    attempts: int
    progress: dict[str, Any]  # for example {"stage": "fetching", "pages_done": 37}
    error: str | None  # the last error, kept while a retry waits
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None


class JobNotFoundError(LookupError):
    pass
