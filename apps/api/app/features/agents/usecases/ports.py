"""What the agents use cases need from outside, written as interfaces.

repo/agent_repo.py implements AgentRepo on Postgres; app/dependencies.py gives the
real URL check. Tests use fakes.
"""

import uuid
from collections.abc import Awaitable, Callable
from typing import Protocol

from app.features.agents.domain.agent import Agent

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
