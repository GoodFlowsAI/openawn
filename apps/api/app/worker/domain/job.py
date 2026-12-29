"""A job from the queue, as the worker sees it."""

import uuid
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Job:
    id: int
    kind: str  # for example "crawl_site"; picks the handler that runs it
    agent_id: uuid.UUID | None
    payload: dict[str, Any]
    attempts: int  # attempts so far, including the one running now
    max_attempts: int
