import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from tests.database.factories import make_agent


def test_new_agent_starts_importing_with_a_200_page_limit(db: Session) -> None:
    agent = make_agent(db)

    assert agent.id is not None
    assert agent.status == "importing"
    assert agent.page_limit == 200
    assert agent.created_at is not None


def test_unknown_agent_status_is_refused(db: Session) -> None:
    agent = make_agent(db)

    agent.status = "paused"
    with pytest.raises(IntegrityError):
        db.flush()
