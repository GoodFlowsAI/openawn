"""What the agents use cases need from outside, written as interfaces.

repo/agent_repo.py implements AgentRepo on Postgres; app/dependencies.py gives the
real URL check. Tests use fakes.
"""

import uuid
from collections.abc import Awaitable, Callable
from datetime import datetime
from typing import Protocol

from app.features.agents.domain.agent import Agent
from app.features.agents.domain.agent_settings import SettingsChange

# Raises InvalidSiteUrl unless the address is a public website we may fetch
# (not localhost, not a private network address).
CheckUrl = Callable[[str], Awaitable[None]]


class AgentRepo(Protocol):
    async def add(self, site_url: str, embedding_model: str) -> Agent:
        """Save a new agent, status importing, and return it."""

    async def get(self, agent_id: uuid.UUID) -> Agent | None:
        """The agent, or None if there is no such agent."""

    async def set_status(self, agent_id: uuid.UUID, status: str) -> None:
        """importing, ready or failed."""

    async def set_name_if_empty(self, agent_id: uuid.UUID, name: str) -> None:
        """Give the agent a name unless it has one (an owner's own name is kept)."""

    async def finish_sync(self, agent_id: uuid.UUID, status: str) -> None:
        """Set ready or failed at the end of an import; ready also records last_synced_at."""

    async def claim(self, agent_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        """Make the user the owner unless someone else is; False if someone else is."""

    async def owned_by(self, user_id: uuid.UUID) -> list[Agent]:
        """The user's agents, newest first."""

    async def update_settings(self, agent_id: uuid.UUID, change: SettingsChange) -> None:
        """Save the fields of the change that are not None."""

    async def set_live(self, agent_id: uuid.UUID, now: datetime) -> bool:
        """Record live_at unless it is set; True if this call set it."""
