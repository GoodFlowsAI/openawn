from app.core.database import engine
from tests.database.setup_db import TEST_DATABASE_URL


def test_the_apps_own_engine_points_at_the_test_database() -> None:
    assert engine.url.render_as_string(hide_password=False) == TEST_DATABASE_URL
