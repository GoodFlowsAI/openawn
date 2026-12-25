import uuid

import pytest

from app.features.chat.domain.chat_agent import ChatAgent
from app.features.chat.domain.limits import (
    PER_AGENT,
    PER_IP,
    PER_VISITOR,
    RateLimitedError,
    RecentCounts,
    check_limits,
)
from app.features.chat.domain.question import (
    MAX_CHARS,
    EmptyQuestionError,
    clean_question,
    search_text,
)
from app.features.chat.domain.widget_settings import DEFAULT_COLOR, default_settings


def test_thirty_questions_an_hour_per_visitor() -> None:
    check_limits(RecentCounts(PER_VISITOR - 1, 0, 0))
    with pytest.raises(RateLimitedError):
        check_limits(RecentCounts(PER_VISITOR, 0, 0))
    assert PER_VISITOR == 30


@pytest.mark.parametrize("counts", [RecentCounts(0, PER_IP, 0), RecentCounts(0, 0, PER_AGENT)])
def test_ip_and_agent_limits(counts: RecentCounts) -> None:
    with pytest.raises(RateLimitedError):
        check_limits(counts)


def test_clean_question() -> None:
    assert clean_question("  What   are\nthe fees? ") == "What are the fees?"
    assert len(clean_question("x" * 5000)) == MAX_CHARS
    with pytest.raises(EmptyQuestionError):
        clean_question(" \n ")


def test_short_follow_ups_are_searched_with_the_question_before() -> None:
    assert search_text("And on Saturday?", ["What are your hours?"]) == (
        "What are your hours? And on Saturday?"
    )
    assert search_text("Where is the Kochi campus exactly?", ["Fees?"]) == (
        "Where is the Kochi campus exactly?"
    )
    assert search_text("Fees?", []) == "Fees?"


def test_widget_defaults_come_from_the_site() -> None:
    unnamed = ChatAgent(uuid.uuid4(), None, "https://www.riyada-x.ae/about/")

    settings = default_settings(unnamed)

    assert settings.name == "riyada-x.ae"
    assert settings.site_host == "riyada-x.ae"
    assert settings.greeting == "Hi! Ask me anything about riyada-x.ae."
    assert settings.color == DEFAULT_COLOR
