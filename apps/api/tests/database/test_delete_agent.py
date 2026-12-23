from sqlalchemy.orm import Session

from app.features.agents.repo.tables import Agent
from app.features.crawl.repo.tables import Chunk, Page
from app.worker.tables import Job
from tests.database.factories import count_rows, make_agent, make_chunk, make_job, make_page


def test_deleting_an_agent_deletes_its_pages_chunks_and_jobs(db: Session) -> None:
    agent = make_agent(db)
    make_chunk(db, make_page(db, agent))
    make_job(db, agent)

    db.delete(agent)
    db.flush()

    assert count_rows(db, Agent) == 0
    assert count_rows(db, Page) == 0
    assert count_rows(db, Chunk) == 0
    assert count_rows(db, Job) == 0


def test_deleting_an_agent_keeps_other_agents_content(db: Session) -> None:
    deleted = make_agent(db)
    kept = make_agent(db)
    make_chunk(db, make_page(db, deleted))
    make_chunk(db, make_page(db, kept))

    db.delete(deleted)
    db.flush()

    assert count_rows(db, Page) == 1
    assert count_rows(db, Chunk) == 1


def test_deleting_a_page_deletes_its_chunks(db: Session) -> None:
    agent = make_agent(db)
    page = make_page(db, agent)
    make_chunk(db, page)

    db.delete(page)
    db.flush()

    assert count_rows(db, Chunk) == 0
    assert count_rows(db, Agent) == 1
