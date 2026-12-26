"""Hold back the start of a streamed reply while it could still be a marker.

The model replies NOT_SURE alone when it can't answer, and starts with GREETING
when the visitor only greeted, thanked or said goodbye. The first pieces of a
reply are held until they can't be either marker; after that, every piece passes
straight through. A visitor never sees "NOT_" or "GREETING" flash on screen.
"""

from app.rag.answer.prompt import GREETING, NOT_SURE


def _could_be(marker: str, start: str) -> bool:
    return marker.startswith(start) or start.startswith(marker)


class MarkerFilter:
    def __init__(self) -> None:
        self.held = ""
        self.passing = False
        self.greeting = False  # the reply started with GREETING (now dropped)

    def feed(self, piece: str) -> str:
        """What to show now (maybe nothing)."""
        if self.passing:
            return piece
        self.held += piece
        start = self.held.lstrip()
        if _could_be(NOT_SURE, start):
            return ""  # still the marker, or the start of it
        if start.startswith(GREETING):
            rest = start[len(GREETING) :].lstrip()
            if not rest:
                return ""  # the marker; wait for the greeting itself
            self.greeting = self.passing = True
            self.held = ""
            return rest
        if GREETING.startswith(start):
            return ""
        self.passing = True
        shown, self.held = self.held, ""
        return shown

    def is_not_sure(self) -> bool:
        """At the end of the reply: was it NOT_SURE (or empty, or a bare marker)?"""
        return not self.passing
