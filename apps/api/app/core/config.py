"""Settings, read from environment variables (see .env.example)."""

import os
from dataclasses import dataclass

# Matches the db service in docker-compose.yml.
LOCAL_DATABASE_URL = "postgresql://openawn:openawn@localhost:5432/openawn"


@dataclass(frozen=True)
class Settings:
    database_url: str  # always in SQLAlchemy form: postgresql+psycopg://...


def get_settings() -> Settings:
    database_url = os.environ.get("DATABASE_URL") or LOCAL_DATABASE_URL
    return Settings(database_url=sqlalchemy_url(database_url))


def sqlalchemy_url(url: str) -> str:
    """Add the driver name SQLAlchemy needs.

    Neon and .env.example give postgresql://...; SQLAlchemy needs postgresql+psycopg://...
    """
    if url.startswith("postgres://"):
        url = "postgresql://" + url.removeprefix("postgres://")
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url.removeprefix("postgresql://")
    return url
