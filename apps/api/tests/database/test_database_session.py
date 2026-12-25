"""The app's own async connection (app/core/database.py), on DATABASE_URL."""

import pytest
from sqlalchemy import text

from app.core.database import engine, get_session


@pytest.mark.anyio
async def test_get_session_can_query_the_database() -> None:
    async for session in get_session():
        assert (await session.execute(text("SELECT 1"))).scalar() == 1

    await engine.dispose()
