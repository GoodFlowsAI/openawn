"""How the tests get their own database.

They use openawn_test on the local Postgres (start it with `make db`), so they
never touch your local data. Set TEST_DATABASE_URL to use another one.
"""

import os

from alembic.config import Config
from sqlalchemy import create_engine, make_url, text

from app.core.config import sqlalchemy_url

TEST_DATABASE_URL = sqlalchemy_url(
    os.environ.get("TEST_DATABASE_URL")
    or "postgresql://openawn:openawn@localhost:5432/openawn_test"
)


def create_test_database() -> None:
    """Create the test database the first time; later runs reuse it."""
    url = make_url(TEST_DATABASE_URL)
    server = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with server.connect() as connection:
        exists = connection.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": url.database}
        ).scalar()
        if not exists:
            connection.execute(text(f'CREATE DATABASE "{url.database}"'))
    server.dispose()


def alembic_config() -> Config:
    """Alembic settings that point the migrations at the test database."""
    config = Config()
    config.set_main_option("script_location", "migrations")
    # Alembic config values treat % as special, so it is doubled.
    config.set_main_option("sqlalchemy.url", TEST_DATABASE_URL.replace("%", "%%"))
    return config
