import pytest

from app.core.config import get_settings, sqlalchemy_url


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


def test_embedding_model_defaults_to_voyage_4(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EMBEDDING_MODEL", "")  # .env.example leaves it empty
    assert get_settings().embedding_model == "voyage-4/1024"


def test_embedding_model_can_be_changed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EMBEDDING_MODEL", "voyage-4-lite/1024")
    assert get_settings().embedding_model == "voyage-4-lite/1024"


def test_the_embedding_key_is_read_but_never_printed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EMBEDDING_API_KEY", "pa-not-a-real-key")
    settings = get_settings()
    assert settings.embedding_api_key == "pa-not-a-real-key"
    assert "pa-not-a-real-key" not in repr(settings)
