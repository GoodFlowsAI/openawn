"""How many questions may be asked in an hour.

Counted from the messages table (no Redis). A visitor is the random id the widget
keeps in the browser; the IP limit is higher because a whole office or college
can share one address, and it catches a visitor who clears their id.
"""

from dataclasses import dataclass

PER_VISITOR = 30  # launch criterion: one visitor, at most 30 messages an hour
PER_IP = 300
PER_AGENT = 2000  # caps the owner's model bill if a bot floods one agent


@dataclass(frozen=True)
class RecentCounts:
    """Visitor questions in the last hour."""

    visitor: int
    ip: int
    agent: int


class RateLimitedError(Exception):
    pass


def check_limits(counts: RecentCounts) -> None:
    if counts.visitor >= PER_VISITOR or counts.ip >= PER_IP:
        raise RateLimitedError("Too many questions. Please try again in an hour.")
    if counts.agent >= PER_AGENT:
        raise RateLimitedError("This assistant is very busy. Please try again later.")
