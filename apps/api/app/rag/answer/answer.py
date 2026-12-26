"""Answer a question from the passages search found, streaming the reply.

The model replying NOT_SURE means no answer: a single NotSure event, and the
visitor gets the lead form. Otherwise the reply streams as Token events, then one
Sources event lists the pages it cites. A greeting (the model starts with GREETING)
gets a short reply and no sources. With no passages the model is still asked, so a
greeting gets its reply; anything else is NotSure.
"""

from collections.abc import AsyncIterator
from dataclasses import dataclass

from app.rag.answer.citations import sources_for, without_markers
from app.rag.answer.events import AnswerEvent, NotSure, Sources, Token
from app.rag.answer.markers import MarkerFilter
from app.rag.answer.model import AnswerModel
from app.rag.answer.prompt import SYSTEM, user_turn
from app.rag.retrieval.passage import Passage

# Passages the model reads. Without a re-ranker yet, a few more than the 4 or 5
# a re-ranker would keep, so the right one is less likely to be cut.
PASSAGES_TO_READ = 8
# Earlier messages of the conversation given to the model, for follow-ups such as
# "and on Saturdays?".
HISTORY_MESSAGES = 6


@dataclass(frozen=True)
class Turn:
    role: str  # "user" or "assistant"
    text: str


async def answer(
    question: str,
    passages: list[Passage],
    model: AnswerModel,
    site_name: str,
    history: list[Turn] | None = None,
) -> AsyncIterator[AnswerEvent]:
    passages = passages[:PASSAGES_TO_READ]
    # With nothing found, only a greeting may be shown: hold the reply until the end.
    stream_now = bool(passages)

    messages = _history(history or [])
    messages.append({"role": "user", "content": user_turn(site_name, passages, question)})
    held = MarkerFilter()
    reply = shown_text = ""
    async for piece in model.stream(SYSTEM, messages):
        reply += piece
        if shown := held.feed(piece):
            shown_text += shown
            if stream_now:
                yield Token(shown)

    if held.is_not_sure() or not (stream_now or held.greeting):
        yield NotSure()
        return
    if not stream_now:
        yield Token(shown_text)
    yield Sources(() if held.greeting else sources_for(reply, passages))


def _history(history: list[Turn]) -> list[dict[str, str]]:
    """The last few turns, starting with a user turn, as the model expects."""
    turns = [turn for turn in history if turn.text.strip()][-HISTORY_MESSAGES:]
    while turns and turns[0].role != "user":
        turns = turns[1:]
    return [{"role": turn.role, "content": without_markers(turn.text)} for turn in turns]
