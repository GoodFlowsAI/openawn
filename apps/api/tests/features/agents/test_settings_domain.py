import uuid

import pytest

from app.features.agents.domain.agent_settings import (
    InvalidSettingsError,
    SettingsChange,
    clean_change,
)
from app.features.agents.domain.install import install_snippet
from app.features.agents.domain.live_site import is_on_site


def test_settings_are_cleaned() -> None:
    change = clean_change(
        SettingsChange(" Lumen  Help ", "#1a3d7c", " Hi! ", "left", (" Fees? ", "Fees?", "Hours?"))
    )
    assert change == SettingsChange("Lumen Help", "#1A3D7C", "Hi!", "left", ("Fees?", "Hours?"))
    assert clean_change(SettingsChange()) == SettingsChange()


@pytest.mark.parametrize(
    "change",
    [
        SettingsChange(name="  "),
        SettingsChange(name="x" * 61),
        SettingsChange(color="red"),
        SettingsChange(color="#12345"),
        SettingsChange(position="top"),
        SettingsChange(starter_questions=tuple(f"Q{i}?" for i in range(6))),
    ],
)
def test_bad_settings_are_refused(change: SettingsChange) -> None:
    with pytest.raises(InvalidSettingsError):
        clean_change(change)


@pytest.mark.parametrize(
    ("page_host", "live"),
    [
        ("www.amrita.edu", True),
        ("amrita.edu", True),
        ("admissions.amrita.edu", True),
        ("notamrita.edu", False),
        ("amrita.edu.evil.example", False),
        ("localhost", False),
        (None, False),
    ],
)
def test_live_only_on_the_agents_own_site(page_host: str | None, live: bool) -> None:
    assert is_on_site("https://www.amrita.edu/", page_host) is live


def test_the_install_line() -> None:
    agent_id = uuid.UUID(int=1)
    assert install_snippet("https://w.example/widget.js", "https://api.example", agent_id) == (
        f'<script src="https://w.example/widget.js" data-agent="{agent_id}" '
        'data-api="https://api.example" defer></script>'
    )
