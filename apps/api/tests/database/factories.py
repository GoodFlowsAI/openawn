"""Small helpers that insert one row each, so tests read as plain steps."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.model_base import Base
from app.features.agents.repo.tables import AgentRow
from app.features.crawl.repo.tables import EMBEDDING_DIMENSIONS, ChunkRow, PageRow
from app.worker.repo.tables import JobRow


def make_agent(db: Session, site_url: str = "https://example.com") -> AgentRow:
    agent = AgentRow(site_url=site_url, embedding_model="test-model/1024")
    db.add(agent)
    db.flush()
    return agent


def make_page(
    db: Session, agent: AgentRow, url: str = "https://example.com/", status: str = "indexed"
) -> PageRow:
    page = PageRow(agent_id=agent.id, url=url, title="Example page", status=status)
    db.add(page)
    db.flush()
    return page


def make_chunk(
    db: Session,
    page: PageRow,
    content: str = "Some text from the page.",
    heading: str | None = None,
    embedding: list[float] | None = None,
) -> ChunkRow:
    chunk = ChunkRow(
        agent_id=page.agent_id,
        page_id=page.id,
        position=0,
        url=page.url,
        title=page.title or page.url,
        heading=heading,
        content=content,
        token_count=len(content.split()),
        embedding=embedding or unit_vector(0),
    )
    db.add(chunk)
    db.flush()
    return chunk


def make_job(
    db: Session, agent: AgentRow, kind: str = "crawl_site", status: str = "queued"
) -> JobRow:
    job = JobRow(kind=kind, agent_id=agent.id, status=status)
    db.add(job)
    db.flush()
    return job


def unit_vector(axis: int) -> list[float]:
    """A vector of 1024 numbers that points along one axis.

    Two different axes are unrelated (cosine distance 1); the same axis is a
    perfect match (distance 0). That makes the expected search order obvious.
    """
    vector = [0.0] * EMBEDDING_DIMENSIONS
    vector[axis] = 1.0
    return vector


def count_rows(db: Session, model: type[Base]) -> int:
    return db.scalar(select(func.count()).select_from(model))
