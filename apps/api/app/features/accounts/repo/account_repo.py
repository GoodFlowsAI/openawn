"""Users, sessions and sign-in links on Postgres. Each method is one short transaction."""

import uuid
from datetime import datetime

from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.features.accounts.domain.user import User
from app.features.accounts.repo.tables import LoginLinkRow, SessionRow, UserRow


class SqlAccountRepo:
    """Implements usecases/ports.py AccountRepo."""

    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self.sessions = sessions

    async def get_user(self, user_id: uuid.UUID) -> User | None:
        async with self.sessions() as session:
            row = await session.get(UserRow, user_id)
            return User(row.id, row.email, row.name) if row else None

    async def user_by_email(self, email: str, name: str | None) -> User:
        async with self.sessions.begin() as session:
            row = (
                await session.execute(
                    insert(UserRow)
                    .values(email=email, name=name)
                    .on_conflict_do_update(
                        index_elements=[UserRow.email],
                        set_={"name": func.coalesce(UserRow.name, name)},
                    )
                    .returning(UserRow)
                )
            ).scalar_one()
            return User(row.id, row.email, row.name)

    async def add_session(self, user_id: uuid.UUID, token_hash: str, expires_at: datetime) -> None:
        async with self.sessions.begin() as session:
            session.add(SessionRow(token_hash=token_hash, user_id=user_id, expires_at=expires_at))

    async def user_for_session(self, token_hash: str, now: datetime) -> User | None:
        async with self.sessions() as session:
            row = (
                await session.execute(
                    select(UserRow)
                    .join(SessionRow, SessionRow.user_id == UserRow.id)
                    .where(SessionRow.token_hash == token_hash, SessionRow.expires_at > now)
                )
            ).scalar_one_or_none()
            return User(row.id, row.email, row.name) if row else None

    async def delete_session(self, token_hash: str) -> None:
        async with self.sessions.begin() as session:
            await session.execute(delete(SessionRow).where(SessionRow.token_hash == token_hash))

    async def add_link(self, email: str, token_hash: str, expires_at: datetime) -> None:
        async with self.sessions.begin() as session:
            session.add(LoginLinkRow(token_hash=token_hash, email=email, expires_at=expires_at))

    async def links_since(self, email: str, since: datetime) -> int:
        async with self.sessions() as session:
            query = select(func.count()).where(
                LoginLinkRow.email == email, LoginLinkRow.created_at > since
            )
            return (await session.execute(query)).scalar_one()

    async def use_link(self, token_hash: str, now: datetime) -> str | None:
        async with self.sessions.begin() as session:
            return (
                await session.execute(
                    update(LoginLinkRow)
                    .where(
                        LoginLinkRow.token_hash == token_hash,
                        LoginLinkRow.used_at.is_(None),
                        LoginLinkRow.expires_at > now,
                    )
                    .values(used_at=now)
                    .returning(LoginLinkRow.email)
                )
            ).scalar_one_or_none()
