"""What the leads use cases need from outside. repo/lead_repo.py implements LeadRepo;
app/links.py reaches the agents and accounts features through their use cases."""

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from app.features.leads.domain.lead import Lead, LeadDetails

SendEmail = Callable[[str, str, str], Awaitable[None]]  # (to, subject, text)
# Queue the job that emails the owner about one lead.
QueueLeadEmail = Callable[[uuid.UUID, uuid.UUID], Awaitable[None]]  # (agent_id, lead_id)


@dataclass(frozen=True)
class LeadAgent:
    name: str
    site_host: str
    owner_email: str | None  # None until an owner saves the agent


class LeadAgents(Protocol):
    async def get(self, agent_id: uuid.UUID) -> LeadAgent | None: ...


class LeadRepo(Protocol):
    async def add(
        self,
        agent_id: uuid.UUID,
        visitor_id: str,
        conversation_id: uuid.UUID | None,
        details: LeadDetails,
    ) -> Lead: ...

    async def counts_since(
        self, agent_id: uuid.UUID, visitor_id: str, since: datetime
    ) -> tuple[int, int]:
        """(this visitor's leads, this agent's leads) since then."""

    async def get(self, lead_id: uuid.UUID) -> Lead | None: ...

    async def for_agent(self, agent_id: uuid.UUID) -> list[Lead]:
        """Newest first."""

    async def mark_emailed(self, lead_id: uuid.UUID, now: datetime) -> None: ...
