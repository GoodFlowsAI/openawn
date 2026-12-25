"""Answer a started turn, streaming, and save the reply when it is complete."""

import logging
from collections.abc import AsyncIterator
from dataclasses import dataclass

from app.features.chat.domain.question import search_text
from app.features.chat.usecases.ports import ChatRepo, MakeAnswerModel, Search
from app.features.chat.usecases.start_turn import ASSISTANT, USER, StartedTurn
from app.rag.answer.answer import answer
from app.rag.answer.events import AnswerEvent, NotSure, Sources, Token
from app.rag.answer.model import AnswerModelError
from app.rag.embeddings.embedder import EmbeddingError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Failed:
    """Search or the model failed. Nothing is saved; the visitor can ask again."""

    message: str = "Sorry, I couldn't answer just now. Please try again."


ChatEvent = AnswerEvent | Failed


async def stream_reply(
    turn: StartedTurn, search: Search, make_model: MakeAnswerModel, repo: ChatRepo
) -> AsyncIterator[ChatEvent]:
    earlier = [t.text for t in turn.history if t.role == USER]
    reply = ""
    try:
        passages = await search.search(turn.agent.id, search_text(turn.question, earlier))
        events = answer(
            turn.question, passages, make_model(), turn.agent.display_name, turn.history
        )
        async for event in events:
            if isinstance(event, Token):
                reply += event.text
            elif isinstance(event, Sources):
                await repo.add_message(turn.conversation_id, ASSISTANT, reply, event.sources)
            elif isinstance(event, NotSure):
                await repo.add_message(turn.conversation_id, ASSISTANT, "", not_sure=True)
            yield event
    except (AnswerModelError, EmbeddingError) as error:
        logger.warning("No answer for agent %s: %s", turn.agent.id, error)
        yield Failed()
