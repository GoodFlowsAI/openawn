"""What the answer step sends back while it answers, in order:

Token, Token, ..., then Sources. Or a single NotSure, with no tokens at all.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Token:
    text: str  # the next piece of the answer, to show as it arrives


@dataclass(frozen=True)
class Source:
    url: str
    title: str


@dataclass(frozen=True)
class Sources:
    sources: tuple[Source, ...]  # the pages the answer cites; none for a greeting


@dataclass(frozen=True)
class NotSure:
    """The site's content doesn't answer the question: show the lead form."""


AnswerEvent = Token | Sources | NotSure
