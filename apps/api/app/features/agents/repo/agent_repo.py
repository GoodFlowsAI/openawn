"""Agents on Postgres (the agents table from migration 0001).

Each method is one short transaction.
"""

import uuid

from sqlalchemy import func, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.features.agents.domain.agent import READY, Agent
from app.features.agents.repo.tables import AgentRow


class SqlAgentRepo:
    """Implements usecases/ports.py AgentRepo."""

    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self.sessions = sessions

    async def add(self, site_url: str, embedding_model: str) -> Agent:
        async with self.sessions.begin() as session:
            row = AgentRow(site_url=site_url, embedding_model=embedding_model)
            session.add(row)
            await session.flush()
            await session.refresh(row)  # read the defaults Postgres filled in
            return to_agent(row)

    async def get(self, agent_id: uuid.UUID) -> Agent | None:
        async with self.sessions() as session:
            row = await session.get(AgentRow, agent_id)
            return to_agent(row) if row else None

    async def set_status(self, agent_id: uuid.UUID, status: str) -> None:
        async with self.sessions.begin() as session:
            await session.execute(
                update(AgentRow).where(AgentRow.id == agent_id).values(status=status)
            )

    async def set_name_if_empty(self, agent_id: uuid.UUID, name: str) -> None:
        async with self.sessions.begin() as session:
            await session.execute(
                update(AgentRow)
                .where(AgentRow.id == agent_id, AgentRow.name.is_(None))
                .values(name=name)
            )

    async def finish_sync(self, agent_id: uuid.UUID, status: str) -> None:
        values: dict = {"status": status}
        if status == READY:
            values["last_synced_at"] = func.now()
        async with self.sessions.begin() as session:
            await session.execute(update(AgentRow).where(AgentRow.id == agent_id).values(**values))


def to_agent(row: AgentRow) -> Agent:
    return Agent(
        id=row.id,
        site_url=row.site_url,
        name=row.name,
        status=row.status,
        page_limit=row.page_limit,
        embedding_model=row.embedding_model,
        last_synced_at=row.last_synced_at,
        created_at=row.created_at,
    )
