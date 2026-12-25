"""Leads on Postgres. Each method is one short transaction."""

import uuid
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.features.leads.domain.lead import Lead, LeadDetails
from app.features.leads.repo.tables import LeadRow


class SqlLeadRepo:
    """Implements usecases/ports.py LeadRepo."""

    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self.sessions = sessions

    async def add(
        self,
        agent_id: uuid.UUID,
        visitor_id: str,
        conversation_id: uuid.UUID | None,
        details: LeadDetails,
    ) -> Lead:
        async with self.sessions.begin() as session:
            row = LeadRow(
                agent_id=agent_id,
                visitor_id=visitor_id,
                conversation_id=conversation_id,
                name=details.name,
                phone=details.phone,
                email=details.email,
                question=details.question,
            )
            session.add(row)
            await session.flush()
            await session.refresh(row)
            return to_lead(row)

    async def counts_since(
        self, agent_id: uuid.UUID, visitor_id: str, since: datetime
    ) -> tuple[int, int]:
        async with self.sessions() as session:
            query = select(
                func.count().filter(LeadRow.visitor_id == visitor_id), func.count()
            ).where(LeadRow.agent_id == agent_id, LeadRow.created_at > since)
            by_visitor, by_agent = (await session.execute(query)).one()
            return by_visitor, by_agent

    async def get(self, lead_id: uuid.UUID) -> Lead | None:
        async with self.sessions() as session:
            row = await session.get(LeadRow, lead_id)
            return to_lead(row) if row else None

    async def for_agent(self, agent_id: uuid.UUID) -> list[Lead]:
        async with self.sessions() as session:
            query = (
                select(LeadRow)
                .where(LeadRow.agent_id == agent_id)
                .order_by(LeadRow.created_at.desc())
            )
            return [to_lead(row) for row in (await session.execute(query)).scalars()]

    async def mark_emailed(self, lead_id: uuid.UUID, now: datetime) -> None:
        async with self.sessions.begin() as session:
            await session.execute(
                update(LeadRow).where(LeadRow.id == lead_id).values(emailed_at=now)
            )


def to_lead(row: LeadRow) -> Lead:
    return Lead(
        id=row.id,
        agent_id=row.agent_id,
        conversation_id=row.conversation_id,
        name=row.name,
        phone=row.phone,
        email=row.email,
        question=row.question,
        created_at=row.created_at,
        emailed_at=row.emailed_at,
    )
