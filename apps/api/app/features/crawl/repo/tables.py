"""The pages and chunks tables: what a crawl saves for each agent.

The tables themselves are created by migrations/versions/0001_content_tables.py.
"""

import uuid
from datetime import datetime

from pgvector.sqlalchemy import HALFVEC
from sqlalchemy import BigInteger, ForeignKey, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.model_base import Base

EMBEDDING_DIMENSIONS = 1024


class PageRow(Base):
    """One page of the agent's website."""

    __tablename__ = "pages"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    agent_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("agents.id", ondelete="CASCADE"))
    url: Mapped[str]  # unique per agent
    title: Mapped[str | None]
    status: Mapped[str]  # indexed, skipped or failed
    reason: Mapped[str | None]  # why skipped or failed, for example "http 404"
    http_status: Mapped[int | None]
    sitemap_lastmod: Mapped[datetime | None]
    content: Mapped[str | None]  # cleaned Markdown
    content_hash: Mapped[str | None]  # SHA-256 of content; same hash on re-sync = no new chunks
    chunk_count: Mapped[int] = mapped_column(server_default=text("0"))
    fetched_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class ChunkRow(Base):
    """One searchable piece of a page.

    Postgres also keeps a `search_text` column (tsvector) for full-text search,
    generated from title, heading and content. It is not mapped here because
    Python never reads or writes it.
    """

    __tablename__ = "chunks"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    agent_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("agents.id", ondelete="CASCADE"))
    page_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("pages.id", ondelete="CASCADE"))
    position: Mapped[int]  # order inside the page, from 0
    url: Mapped[str]  # copied from the page, so a citation needs no join
    title: Mapped[str]
    heading: Mapped[str | None]  # heading path, for example "Admissions > Fees"
    content: Mapped[str]
    token_count: Mapped[int]
    embedding: Mapped[list[float]] = mapped_column(HALFVEC(EMBEDDING_DIMENSIONS))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
