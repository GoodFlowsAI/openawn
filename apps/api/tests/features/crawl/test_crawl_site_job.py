"""The worker runs a queued crawl_site job end to end on the local test Postgres,
against the fixture website, with the fake embedder."""

from collections.abc import AsyncIterator

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session

from app.features.agents.repo.agent_repo import SqlAgentRepo
from app.features.crawl.app.jobs import crawl_site_handler
from app.rag.embeddings.fake import FakeEmbedder
from app.worker.repo.job_repo import SqlJobRepo
from app.worker.usecases.run_next_job import run_next_job
from tests.database.setup_db import TEST_DATABASE_URL
from tests.features.crawl.school_site import school_site
from tests.rag.fixture_site import Response, serve


@pytest.fixture
async def sessions(db: Session) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    """`db` empties the tables first."""
    engine = create_async_engine(TEST_DATABASE_URL)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


def handlers(sessions: async_sessionmaker[AsyncSession]) -> dict:
    handler = crawl_site_handler(
        sessions, make_embedder=lambda model: FakeEmbedder(), trusted_hosts=frozenset({"127.0.0.1"})
    )
    return {"crawl_site": handler}


@pytest.mark.anyio
async def test_the_worker_imports_a_site(
    sessions: async_sessionmaker[AsyncSession], db: Session
) -> None:
    jobs = SqlJobRepo(sessions)
    with school_site(pages=30, awkward=True) as fixture:
        agent = await SqlAgentRepo(sessions).add(fixture.url + "/", "fake/1024")
        job_id = await jobs.add("crawl_site", agent.id, {})
        assert await run_next_job(jobs, handlers(sessions), "worker-1")

    job = await jobs.find(job_id)
    assert job is not None
    assert job.status == "done", job.error
    assert job.progress["stage"] == "done"
    # Fetched: home, 30 pages, /gone, /tiny, /copy-of-page-1. The PDF and /private/staff are not.
    assert (job.progress["pages_done"], job.progress["pages_indexed"]) == (34, 31)

    stored = await SqlAgentRepo(sessions).get(agent.id)
    assert stored is not None
    assert (stored.status, stored.name) == ("ready", "Green Valley School")
    assert stored.last_synced_at is not None

    counts = dict(db.execute(text("SELECT status, count(*) FROM pages GROUP BY status")).all())
    assert counts == {"indexed": 31, "skipped": 4, "failed": 1}
    chunk_total = db.execute(text("SELECT sum(chunk_count) FROM pages")).scalar()
    assert db.execute(text("SELECT count(*) FROM chunks")).scalar() == chunk_total
    hit = db.execute(
        text("SELECT url FROM chunks WHERE search_text @@ plainto_tsquery('simple', 'canteen')")
    ).first()
    assert hit is not None  # full-text search finds the imported text


@pytest.mark.anyio
async def test_the_last_failed_attempt_marks_the_agent_failed(
    sessions: async_sessionmaker[AsyncSession], db: Session
) -> None:
    jobs = SqlJobRepo(sessions)
    with serve({"/": Response(b"down", status=503)}) as fixture:
        agent = await SqlAgentRepo(sessions).add(fixture.url + "/", "fake/1024")
        job_id = await jobs.add("crawl_site", agent.id, {})
        db.execute(text("UPDATE jobs SET max_attempts = 2 WHERE id = :id"), {"id": job_id})
        db.commit()

        await run_next_job(jobs, handlers(sessions), "worker-1")
        first = await SqlAgentRepo(sessions).get(agent.id)
        assert first is not None and first.status == "importing"  # a retry is coming

        db.execute(text("UPDATE jobs SET run_after = now() WHERE id = :id"), {"id": job_id})
        db.commit()
        await run_next_job(jobs, handlers(sessions), "worker-1")

    job = await jobs.find(job_id)
    stored = await SqlAgentRepo(sessions).get(agent.id)
    assert job is not None and stored is not None
    assert job.status == "failed"
    assert "home page could not be loaded" in (job.error or "")
    assert stored.status == "failed"
