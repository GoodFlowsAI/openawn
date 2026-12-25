"""The interface every answer model follows (Claude, or the fake one)."""

from collections.abc import AsyncIterator
from typing import Protocol


class AnswerModelError(Exception):
    """The provider failed or refused. The message never contains the API key."""


class AnswerModel(Protocol):
    # For example "claude-haiku-5-5"; shown in traces and the eval report.
    model_name: str

    def stream(self, system: str, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        """The reply, piece by piece. messages alternate user and assistant, user last."""
