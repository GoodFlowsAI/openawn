"""Agents on Postgres (the agents table from migration 0001).

Each method is one short transaction.
"""

import uuid
from dataclasses import asdict
from datetime import datetime

from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.features.agents.domain.agent import READY, Agent
from app.features.agents.domain.agent_settings import SettingsChange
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

    async def claim(self, agent_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        async with self.sessions.begin() as session:
            claimed = await session.execute(
                update(AgentRow)
                .where(
                    AgentRow.id == agent_id,
                    or_(AgentRow.owner_id.is_(None), AgentRow.owner_id == user_id),
                )
                .values(owner_id=user_id)
                .returning(AgentRow.id)
            )
            return claimed.scalar_one_or_none() is not None

    async def owned_by(self, user_id: uuid.UUID) -> list[Agent]:
        async with self.sessions() as session:
            rows = await session.execute(
                select(AgentRow)
                .where(AgentRow.owner_id == user_id)
                .order_by(AgentRow.created_at.desc())
            )
            return [to_agent(row) for row in rows.scalars()]

    async def update_settings(self, agent_id: uuid.UUID, change: SettingsChange) -> None:
        values = {key: value for key, value in asdict(change).items() if value is not None}
        if "starter_questions" in values:
            values["starter_questions"] = list(values["starter_questions"])
        if values:
            async with self.sessions.begin() as session:
                await session.execute(
                    update(AgentRow).where(AgentRow.id == agent_id).values(**values)
                )

    async def set_live(self, agent_id: uuid.UUID, now: datetime) -> bool:
        async with self.sessions.begin() as session:
            done = await session.execute(
                update(AgentRow)
                .where(AgentRow.id == agent_id, AgentRow.live_at.is_(None))
                .values(live_at=now)
                .returning(AgentRow.id)
            )
            return done.scalar_one_or_none() is not None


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
        owner_id=row.owner_id,
        color=row.color,
        greeting=row.greeting,
        position=row.position,
        starter_questions=tuple(row.starter_questions),
        live_at=row.live_at,
    )
