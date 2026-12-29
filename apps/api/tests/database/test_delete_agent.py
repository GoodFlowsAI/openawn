from sqlalchemy.orm import Session

from app.features.agents.repo.tables import AgentRow
from app.features.crawl.repo.tables import ChunkRow, PageRow
from app.worker.repo.tables import JobRow
from tests.database.factories import count_rows, make_agent, make_chunk, make_job, make_page


def test_deleting_an_agent_deletes_its_pages_chunks_and_jobs(db: Session) -> None:
    agent = make_agent(db)
    make_chunk(db, make_page(db, agent))
    make_job(db, agent)

    db.delete(agent)
    db.flush()

    assert count_rows(db, AgentRow) == 0
    assert count_rows(db, PageRow) == 0
    assert count_rows(db, ChunkRow) == 0
    assert count_rows(db, JobRow) == 0


def test_deleting_an_agent_keeps_other_agents_content(db: Session) -> None:
    deleted = make_agent(db)
    kept = make_agent(db)
    make_chunk(db, make_page(db, deleted))
    make_chunk(db, make_page(db, kept))

    db.delete(deleted)
    db.flush()

    assert count_rows(db, PageRow) == 1
    assert count_rows(db, ChunkRow) == 1


def test_deleting_a_page_deletes_its_chunks(db: Session) -> None:
    agent = make_agent(db)
    page = make_page(db, agent)
    make_chunk(db, page)

    db.delete(page)
    db.flush()

    assert count_rows(db, ChunkRow) == 0
    assert count_rows(db, AgentRow) == 1
