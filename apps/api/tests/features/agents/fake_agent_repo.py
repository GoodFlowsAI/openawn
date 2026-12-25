"""An in-memory AgentRepo for use-case and route tests: fast, no database."""

import uuid
from dataclasses import replace
from datetime import UTC, datetime

from app.features.agents.domain.agent import IMPORTING, Agent


class FakeAgentRepo:
    def __init__(self) -> None:
        self.agents: dict[uuid.UUID, Agent] = {}

    async def add(self, site_url: str, embedding_model: str) -> Agent:
        agent = Agent(
            id=uuid.uuid4(),
            site_url=site_url,
            name=None,
            status=IMPORTING,
            page_limit=200,
            embedding_model=embedding_model,
            last_synced_at=None,
            created_at=datetime.now(UTC),
        )
        self.agents[agent.id] = agent
        return agent

    async def get(self, agent_id: uuid.UUID) -> Agent | None:
        return self.agents.get(agent_id)

    async def set_status(self, agent_id: uuid.UUID, status: str) -> None:
        self.agents[agent_id] = replace(self.agents[agent_id], status=status)


async def allow_every_url(url: str) -> None:
    """A URL check that accepts everything, for tests that don't look up DNS."""


class BrokenJobRepo:
    """A queue that can't be reached."""

    async def add(self, *args: object) -> int:
        raise ConnectionError("database is down")
