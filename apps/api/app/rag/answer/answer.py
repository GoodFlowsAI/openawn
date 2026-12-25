"""Answer a question from the passages search found, streaming the reply.

No passages, or the model replying NOT_SURE, means no answer: a single NotSure
event, and the visitor gets the lead form. Otherwise the reply streams as Token
events, then one Sources event lists the pages it cites.
"""

from collections.abc import AsyncIterator
from dataclasses import dataclass

from app.rag.answer.citations import sources_for, without_markers
from app.rag.answer.events import AnswerEvent, NotSure, Sources, Token
from app.rag.answer.model import AnswerModel
from app.rag.answer.not_sure import NotSureFilter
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
    if not passages:
        yield NotSure()
        return

    messages = _history(history or [])
    messages.append({"role": "user", "content": user_turn(site_name, passages, question)})
    held = NotSureFilter()
    reply = ""
    async for piece in model.stream(SYSTEM, messages):
        reply += piece
        if shown := held.feed(piece):
            yield Token(shown)

    if held.is_not_sure():
        yield NotSure()
    else:
        yield Sources(sources_for(reply, passages))


def _history(history: list[Turn]) -> list[dict[str, str]]:
    """The last few turns, starting with a user turn, as the model expects."""
    turns = [turn for turn in history if turn.text.strip()][-HISTORY_MESSAGES:]
    while turns and turns[0].role != "user":
        turns = turns[1:]
    return [{"role": turn.role, "content": without_markers(turn.text)} for turn in turns]
