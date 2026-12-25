"""Hold back the start of a streamed reply until it can't be the NOT_SURE marker.

The model replies NOT_SURE alone when it can't answer. The first pieces of a
reply are held until they differ from the marker; after that, every piece passes
straight through. A visitor never sees "NOT_" flash on screen.
"""

from app.rag.answer.prompt import NOT_SURE


class NotSureFilter:
    def __init__(self) -> None:
        self.held = ""
        self.passing = False

    def feed(self, piece: str) -> str:
        """What to show now (maybe nothing)."""
        if self.passing:
            return piece
        self.held += piece
        start = self.held.lstrip()
        if NOT_SURE.startswith(start) or start.startswith(NOT_SURE):
            return ""  # still the marker, or the start of it
        self.passing = True
        shown, self.held = self.held, ""
        return shown

    def is_not_sure(self) -> bool:
        """At the end of the reply: was it the marker (or empty)?"""
        return not self.passing
