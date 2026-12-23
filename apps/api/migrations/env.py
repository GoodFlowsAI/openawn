"""Alembic runs this file for every migration command.

It connects to the database and runs the migrations in versions/. The URL comes
from DATABASE_URL, unless the caller set one on the Alembic config (the tests do,
to use their own database).
"""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine

from app.core.config import get_settings, sqlalchemy_url

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

if context.is_offline_mode():
    raise SystemExit("Offline mode (--sql) is not supported: run migrations against a database.")


def database_url() -> str:
    url_from_caller = config.get_main_option("sqlalchemy.url")
    if url_from_caller:
        return sqlalchemy_url(url_from_caller)
    return get_settings().database_url


engine = create_engine(database_url())
with engine.connect() as connection:
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
