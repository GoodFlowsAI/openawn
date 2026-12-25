import uuid

import pytest

from app.features.chat.domain.chat_agent import UnknownAgentError
from app.features.chat.domain.limits import RateLimitedError, RecentCounts
from app.features.chat.usecases.get_widget_settings import get_widget_settings
from app.features.chat.usecases.start_turn import Visitor, start_turn
from app.features.chat.usecases.stream_reply import Failed, stream_reply
from app.rag.answer.events import NotSure, Source, Sources, Token
from app.rag.answer.fake import FakeModel
from app.rag.answer.model import AnswerModelError
from app.rag.embeddings.embedder import EmbeddingError
from tests.features.chat.fakes import AGENT, FakeChatAgents, FakeChatRepo, FakeSearch, fees_page

pytestmark = pytest.mark.anyio
VISITOR = Visitor("visitor-123", "iphash")


async def ask(repo, question="What are the fees?", conversation_id=None, search=None, model=None):
    turn = await start_turn(AGENT.id, question, conversation_id, VISITOR, FakeChatAgents(), repo)
    search = search or FakeSearch([fees_page()])
    model = model or FakeModel("Fees are 500 a term [1].")
    events = [e async for e in stream_reply(turn, search, lambda: model, repo)]
    return turn, events


async def test_a_question_is_saved_then_answered_and_the_answer_saved() -> None:
    repo = FakeChatRepo()

    turn, events = await ask(repo)

    assert "".join(e.text for e in events if isinstance(e, Token)) == "Fees are 500 a term [1]."
    assert events[-1] == Sources((Source("https://www.greenvalley.edu/fees", "Fees"),))
    assert [(m.role, m.text) for m in repo.messages] == [
        ("user", "What are the fees?"),
        ("assistant", "Fees are 500 a term [1]."),
    ]
    assert repo.messages[1].sources == events[-1].sources


async def test_not_sure_is_saved_as_not_sure() -> None:
    repo = FakeChatRepo()

    _, events = await ask(repo, "Is there parking?", model=FakeModel("NOT_SURE"))

    assert events == [NotSure()]
    assert repo.messages[-1].not_sure and repo.messages[-1].text == ""


async def test_a_follow_up_continues_the_conversation_and_searches_with_context() -> None:
    repo = FakeChatRepo()
    first, _ = await ask(repo, "What are your hours?")
    search = FakeSearch([fees_page()])
    model = FakeModel("8 to 5 [1].")

    second, _ = await ask(repo, "And Saturday?", first.conversation_id, search, model)

    assert second.conversation_id == first.conversation_id
    assert search.questions == ["What are your hours? And Saturday?"]
    sent = model.calls[0][1]
    assert sent[0] == {"role": "user", "content": "What are your hours?"}


async def test_rate_limited_visitor_is_refused_before_anything_is_saved() -> None:
    repo = FakeChatRepo(counts=RecentCounts(30, 30, 30))

    with pytest.raises(RateLimitedError):
        await ask(repo)
    assert repo.messages == []


async def test_unknown_agent() -> None:
    with pytest.raises(UnknownAgentError):
        await start_turn(uuid.uuid4(), "Fees?", None, VISITOR, FakeChatAgents(), FakeChatRepo())


@pytest.mark.parametrize("error", [AnswerModelError("down"), EmbeddingError("no key")])
async def test_a_failed_search_or_model_gives_an_error_event_and_saves_no_answer(error) -> None:
    repo = FakeChatRepo()

    _, events = await ask(repo, search=FakeSearch(error=error))

    assert events == [Failed()]
    assert [m.role for m in repo.messages] == ["user"]


async def test_widget_settings() -> None:
    settings = await get_widget_settings(AGENT.id, FakeChatAgents())

    assert settings.name == "Green Valley School"
    assert settings.site_host == "greenvalley.edu"
    with pytest.raises(UnknownAgentError):
        await get_widget_settings(uuid.uuid4(), FakeChatAgents())
