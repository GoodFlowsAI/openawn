"""The agents table: one row per customer chatbot (not a LangChain agent).

The table itself is created by migrations/versions/0001_content_tables.py.
"""

import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.model_base import Base


class AgentRow(Base):
    __tablename__ = "agents"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    site_url: Mapped[str]
    name: Mapped[str | None]
    # importing, ready or failed
    status: Mapped[str] = mapped_column(server_default="importing")
    page_limit: Mapped[int] = mapped_column(server_default=text("200"))
    # The model the chunk vectors came from, for example "voyage-4/1024".
    # Vectors from two models can't be compared, so a new model means re-embedding.
    embedding_model: Mapped[str]
    last_synced_at: Mapped[datetime | None]
    # Set when the owner signs in at install (migration 0003); None until then.
    owner_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())
