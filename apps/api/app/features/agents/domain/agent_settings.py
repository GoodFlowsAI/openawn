"""What the owner can change on Customize, and the rules for each field."""

import re
from dataclasses import dataclass

MAX_NAME = 60
MAX_GREETING = 300
MAX_STARTERS = 5
MAX_STARTER = 120


class InvalidSettingsError(ValueError):
    pass


@dataclass(frozen=True)
class SettingsChange:
    """Only the fields that are not None change."""

    name: str | None = None
    color: str | None = None
    greeting: str | None = None
    position: str | None = None
    starter_questions: tuple[str, ...] | None = None


def clean_change(change: SettingsChange) -> SettingsChange:
    name = clean_text(change.name, MAX_NAME, "The name")
    greeting = clean_text(change.greeting, MAX_GREETING, "The greeting")
    color = change.color.strip().upper() if change.color is not None else None
    if color is not None and not re.fullmatch(r"#[0-9A-F]{6}", color):
        raise InvalidSettingsError("The colour must look like #C8F051.")
    if change.position not in (None, "right", "left"):
        raise InvalidSettingsError("The position is right or left.")
    starters = None
    if change.starter_questions is not None:
        cleaned = [
            clean_text(q, MAX_STARTER, "A starter question") for q in change.starter_questions
        ]
        starters = tuple(dict.fromkeys(q for q in cleaned if q))
        if len(starters) > MAX_STARTERS:
            raise InvalidSettingsError(f"Up to {MAX_STARTERS} starter questions.")
    return SettingsChange(name, color, greeting, change.position, starters)


def clean_text(text: str | None, limit: int, what: str) -> str | None:
    if text is None:
        return None
    text = " ".join(text.split())
    if not text:
        raise InvalidSettingsError(f"{what} can't be empty.")
    if len(text) > limit:
        raise InvalidSettingsError(f"{what} can be up to {limit} characters.")
    return text
