from app.core.config import sqlalchemy_url


def test_neon_style_url_gets_the_psycopg_driver() -> None:
    url = "postgresql://user:pass@ep-1.neon.tech/app?sslmode=require"
    expected = "postgresql+psycopg://user:pass@ep-1.neon.tech/app?sslmode=require"
    assert sqlalchemy_url(url) == expected


def test_short_postgres_scheme_also_works() -> None:
    url = "postgres://user:pass@localhost:5432/app"
    assert sqlalchemy_url(url) == "postgresql+psycopg://user:pass@localhost:5432/app"


def test_url_that_already_names_a_driver_is_kept() -> None:
    url = "postgresql+psycopg://user:pass@localhost:5432/app"
    assert sqlalchemy_url(url) == url
