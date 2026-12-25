"""Conversations and messages on Postgres (implements usecases/ports.py ChatRepo)."""

import uuid
from dataclasses import asdict
from datetime import timedelta

from sqlalchemy import func, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import aliased

from app.features.chat.domain.dashboard import ChatStats, ConversationSummary, MessageView
from app.features.chat.domain.limits import RecentCounts
from app.features.chat.repo.tables import ConversationRow, MessageRow
from app.rag.answer.answer import Turn
from app.rag.answer.events import Source

HOUR = timedelta(hours=1)


class SqlChatRepo:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self.sessions = sessions

    async def conversation(
        self, agent_id: uuid.UUID, conversation_id: uuid.UUID | None, visitor_id: str, ip_hash: str
    ) -> uuid.UUID:
        async with self.sessions.begin() as session:
            if conversation_id is not None:
                found = await session.scalar(
                    select(ConversationRow.id).where(
                        ConversationRow.id == conversation_id,
                        ConversationRow.agent_id == agent_id,
                        ConversationRow.visitor_id == visitor_id,
                    )
                )
                if found is not None:
                    return found
            return await session.scalar(
                insert(ConversationRow)
                .values(agent_id=agent_id, visitor_id=visitor_id, ip_hash=ip_hash)
                .returning(ConversationRow.id)
            )

    async def history(self, conversation_id: uuid.UUID) -> list[Turn]:
        async with self.sessions() as session:
            rows = await session.execute(
                select(MessageRow.role, MessageRow.content)
                .where(MessageRow.conversation_id == conversation_id)
                .order_by(MessageRow.id)
            )
            return [Turn(role, content) for role, content in rows]

    async def add_message(
        self,
        conversation_id: uuid.UUID,
        role: str,
        text: str,
        sources: tuple[Source, ...] = (),
        not_sure: bool = False,
    ) -> None:
        async with self.sessions.begin() as session:
            agent_id = await session.scalar(
                update(ConversationRow)
                .where(ConversationRow.id == conversation_id)
                .values(last_message_at=func.now())
                .returning(ConversationRow.agent_id)
            )
            await session.execute(
                insert(MessageRow).values(
                    conversation_id=conversation_id,
                    agent_id=agent_id,
                    role=role,
                    content=text,
                    sources=[asdict(source) for source in sources],
                    not_sure=not_sure,
                )
            )

    async def recent_counts(
        self, agent_id: uuid.UUID, visitor_id: str, ip_hash: str
    ) -> RecentCounts:
        since = func.now() - HOUR
        asked = (
            select(func.count())
            .select_from(MessageRow)
            .join(ConversationRow, ConversationRow.id == MessageRow.conversation_id)
            .where(MessageRow.role == "user", MessageRow.created_at > since)
        )
        async with self.sessions() as session:
            visitor = await session.scalar(asked.where(ConversationRow.visitor_id == visitor_id))
            ip = await session.scalar(asked.where(ConversationRow.ip_hash == ip_hash))
            agent = await session.scalar(asked.where(MessageRow.agent_id == agent_id))
        return RecentCounts(visitor or 0, ip or 0, agent or 0)

    async def conversations_of(self, agent_id: uuid.UUID) -> list[ConversationSummary]:
        first = aliased(MessageRow)
        first_question = (
            select(first.content)
            .where(first.conversation_id == ConversationRow.id, first.role == "user")
            .order_by(first.id)
            .limit(1)
            .correlate(ConversationRow)
            .scalar_subquery()
        )
        query = (
            select(
                ConversationRow.id,
                ConversationRow.created_at,
                ConversationRow.last_message_at,
                func.count(MessageRow.id).filter(MessageRow.role == "user"),
                func.count(MessageRow.id).filter(MessageRow.not_sure),
                first_question,
            )
            .outerjoin(MessageRow, MessageRow.conversation_id == ConversationRow.id)
            .where(ConversationRow.agent_id == agent_id)
            .group_by(ConversationRow.id)
            .order_by(ConversationRow.last_message_at.desc())
            .limit(200)
        )
        async with self.sessions() as session:
            rows = (await session.execute(query)).all()
        return [ConversationSummary(*row) for row in rows]

    async def messages_of(
        self, agent_id: uuid.UUID, conversation_id: uuid.UUID
    ) -> list[MessageView] | None:
        async with self.sessions() as session:
            owner = await session.scalar(
                select(ConversationRow.agent_id).where(ConversationRow.id == conversation_id)
            )
            if owner != agent_id:
                return None
            rows = await session.execute(
                select(MessageRow)
                .where(MessageRow.conversation_id == conversation_id)
                .order_by(MessageRow.id)
            )
            return [
                MessageView(m.role, m.content, m.sources, m.not_sure, m.created_at)
                for m in rows.scalars()
            ]

    async def stats(self, agent_id: uuid.UUID) -> ChatStats:
        answer = MessageRow.role == "assistant"
        query = select(
            func.count(MessageRow.id).filter(MessageRow.role == "user"),
            func.count(MessageRow.id).filter(
                answer, ~MessageRow.not_sure, func.jsonb_array_length(MessageRow.sources) > 0
            ),
            func.count(MessageRow.id).filter(answer, MessageRow.not_sure),
        ).where(MessageRow.agent_id == agent_id)
        conversations = (
            select(func.count())
            .select_from(ConversationRow)
            .where(ConversationRow.agent_id == agent_id)
        )
        async with self.sessions() as session:
            questions, answered, not_sure = (await session.execute(query)).one()
            total = await session.scalar(conversations)
        return ChatStats(total or 0, questions, answered, not_sure)
