"""An agent: one customer's chatbot for one website (not a LangChain agent)."""

import uuid
from dataclasses import dataclass
from datetime import datetime

IMPORTING = "importing"
READY = "ready"
FAILED = "failed"


@dataclass(frozen=True)
class Agent:
    id: uuid.UUID
    site_url: str
    name: str | None
    status: str  # importing, ready or failed
    page_limit: int
    embedding_model: str  # the model its chunk vectors came from, for example "voyage-4/1024"
    last_synced_at: datetime | None
    created_at: datetime
    owner_id: uuid.UUID | None = None  # None until the owner signs in at install
    color: str | None = None  # None: the widget's default colour
    greeting: str | None = None  # None: the widget's default greeting
    position: str = "right"
    starter_questions: tuple[str, ...] = ()
    live_at: datetime | None = None  # first time the widget loaded on the agent's site


class AgentNotFoundError(LookupError):
    pass


class AgentOwnedError(Exception):
    """Someone else already saved this agent to their account."""


class AgentAccessError(Exception):
    """This agent belongs to another account."""
