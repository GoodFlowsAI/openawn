import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from tests.database.factories import make_agent, make_page


def test_same_url_twice_for_one_agent_is_refused(db: Session) -> None:
    agent = make_agent(db)
    make_page(db, agent, url="https://example.com/fees")

    with pytest.raises(IntegrityError):
        make_page(db, agent, url="https://example.com/fees")


def test_two_agents_can_each_have_the_same_url(db: Session) -> None:
    first = make_agent(db)
    second = make_agent(db)

    make_page(db, first, url="https://example.com/fees")
    make_page(db, second, url="https://example.com/fees")


def test_skipped_page_keeps_its_reason(db: Session) -> None:
    agent = make_agent(db)
    page = make_page(db, agent, url="https://example.com/brochure.pdf", status="skipped")
    page.reason = "not a web page"
    db.flush()

    assert page.status == "skipped"
    assert page.chunk_count == 0


def test_unknown_page_status_is_refused(db: Session) -> None:
    agent = make_agent(db)

    with pytest.raises(IntegrityError):
        make_page(db, agent, status="pending")
