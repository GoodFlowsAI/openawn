"""Settings, read from environment variables (see .env.example)."""

import os
from dataclasses import dataclass, field

# Matches the db service in docker-compose.yml.
LOCAL_DATABASE_URL = "postgresql://openawn:openawn@localhost:5432/openawn"
# Model and vector size, recorded on every new agent: vectors from two models can't
# be compared. Changing it means re-embedding each agent's chunks.
DEFAULT_EMBEDDING_MODEL = "voyage-4/1024"
# The model that writes answers. A Haiku-class model by default; the eval picks.
DEFAULT_ANSWER_MODEL = "claude-haiku-5-5"


@dataclass(frozen=True)
class Settings:
    database_url: str  # always in SQLAlchemy form: postgresql+psycopg://...
    embedding_model: str  # for example "voyage-4/1024"
    # repr=False: printing or logging the settings never shows the key.
    embedding_api_key: str = field(default="", repr=False)
    answer_model: str = DEFAULT_ANSWER_MODEL  # for example "claude-haiku-5-5", or "fake"
    answer_api_key: str = field(default="", repr=False)


def get_settings() -> Settings:
    database_url = os.environ.get("DATABASE_URL") or LOCAL_DATABASE_URL
    return Settings(
        database_url=sqlalchemy_url(database_url),
        embedding_model=os.environ.get("EMBEDDING_MODEL") or DEFAULT_EMBEDDING_MODEL,
        embedding_api_key=os.environ.get("EMBEDDING_API_KEY", ""),
        answer_model=os.environ.get("LLM_MODEL") or DEFAULT_ANSWER_MODEL,
        answer_api_key=os.environ.get("LLM_API_KEY", ""),
    )


def sqlalchemy_url(url: str) -> str:
    """Add the driver name SQLAlchemy needs.

    Neon and .env.example give postgresql://...; SQLAlchemy needs postgresql+psycopg://...
    """
    if url.startswith("postgres://"):
        url = "postgresql://" + url.removeprefix("postgres://")
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url.removeprefix("postgresql://")
    return url
