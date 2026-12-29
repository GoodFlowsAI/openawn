"""SqlPageRepo on the local test Postgres."""

from collections.abc import AsyncIterator

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session

from app.features.crawl.domain.page import ChunkToSave, PageToSave
from app.features.crawl.repo.page_repo import SqlPageRepo
from app.rag.embeddings.fake import vector_for
from tests.database.factories import make_agent
from tests.database.setup_db import TEST_DATABASE_URL

URL = "https://example.com/fees"


@pytest.fixture
async def page_repo(db: Session) -> AsyncIterator[SqlPageRepo]:
    engine = create_async_engine(TEST_DATABASE_URL)
    yield SqlPageRepo(async_sessionmaker(engine, expire_on_commit=False))
    await engine.dispose()


def indexed(texts: list[str], content_hash: str = "hash-1") -> PageToSave:
    chunks = tuple(
        ChunkToSave(n, "Fees", content, 10, vector_for(content)) for n, content in enumerate(texts)
    )
    return PageToSave(
        URL, "indexed", http_status=200, title="Fees | Green Valley", content="\n\n".join(texts),
        content_hash=content_hash, chunks=chunks,
    )  # fmt: skip


def chunks_of(db: Session) -> list[tuple]:
    return list(
        db.execute(
            text("SELECT position, url, title, heading, content FROM chunks ORDER BY position")
        ).all()
    )


def page_row(db: Session) -> tuple:
    return tuple(
        db.execute(text("SELECT status, reason, chunk_count, content_hash FROM pages")).one()
    )


@pytest.mark.anyio
async def test_save_a_page_with_its_chunks(page_repo: SqlPageRepo, db: Session) -> None:
    agent = make_agent(db)
    db.commit()
    await page_repo.save_page(agent.id, indexed(["Fees are paid quarterly.", "Late fee: 500."]))
    assert page_row(db) == ("indexed", None, 2, "hash-1")
    assert chunks_of(db) == [
        (0, URL, "Fees | Green Valley", "Fees", "Fees are paid quarterly."),
        (1, URL, "Fees | Green Valley", "Fees", "Late fee: 500."),
    ]
    assert await page_repo.saved_hashes(agent.id) == {URL: "hash-1"}


@pytest.mark.anyio
async def test_saving_again_replaces_the_chunks(page_repo: SqlPageRepo, db: Session) -> None:
    agent = make_agent(db)
    db.commit()
    await page_repo.save_page(agent.id, indexed(["Old one.", "Old two.", "Old three."]))
    await page_repo.save_page(agent.id, indexed(["New text."], content_hash="hash-2"))
    assert page_row(db) == ("indexed", None, 1, "hash-2")
    assert [row.content for row in chunks_of(db)] == ["New text."]
    assert db.execute(text("SELECT count(*) FROM pages")).scalar() == 1


@pytest.mark.anyio
async def test_an_unchanged_page_keeps_its_chunks(page_repo: SqlPageRepo, db: Session) -> None:
    agent = make_agent(db)
    db.commit()
    await page_repo.save_page(agent.id, indexed(["Fees are paid quarterly."]))
    unchanged = PageToSave(
        URL, "indexed", http_status=200, title="Fees | Green Valley", content="same",
        content_hash="hash-1", unchanged=True,
    )  # fmt: skip
    await page_repo.save_page(agent.id, unchanged)
    assert page_row(db) == ("indexed", None, 1, "hash-1")
    assert [row.content for row in chunks_of(db)] == ["Fees are paid quarterly."]


@pytest.mark.anyio
async def test_a_page_that_fails_now_loses_its_chunks(page_repo: SqlPageRepo, db: Session) -> None:
    agent = make_agent(db)
    db.commit()
    await page_repo.save_page(agent.id, indexed(["Fees are paid quarterly."]))
    await page_repo.save_page(agent.id, PageToSave(URL, "failed", "http 404", 404))
    assert page_row(db) == ("failed", "http 404", 0, None)
    assert chunks_of(db) == []
    assert await page_repo.saved_hashes(agent.id) == {}


@pytest.mark.anyio
async def test_vectors_are_stored_and_searchable(page_repo: SqlPageRepo, db: Session) -> None:
    agent = make_agent(db)
    db.commit()
    await page_repo.save_page(agent.id, indexed(["Fees are paid quarterly.", "The bus route."]))
    nearest = db.execute(
        text("SELECT content FROM chunks ORDER BY embedding <=> CAST(:q AS halfvec) LIMIT 1"),
        {"q": str(vector_for("The bus route."))},
    ).scalar()
    assert nearest == "The bus route."


@pytest.mark.anyio
async def test_list_count_and_delete_missing(page_repo: SqlPageRepo, db: Session) -> None:
    agent, other = make_agent(db), make_agent(db, "https://other.example")
    db.commit()
    old_url, pdf_url = "https://example.com/old", "https://example.com/x.pdf"
    old_chunks = indexed(["Old."]).chunks
    await page_repo.save_page(agent.id, indexed(["Fees are paid quarterly.", "Late fee."]))
    await page_repo.save_page(
        agent.id, PageToSave(old_url, "indexed", title="Old", content_hash="h", chunks=old_chunks)
    )
    await page_repo.save_page(agent.id, PageToSave(pdf_url, "skipped", "not a web page"))
    await page_repo.save_page(other.id, PageToSave("https://other.example/", "failed", "timeout"))

    listed = await page_repo.list_pages(agent.id)
    assert [(page.url, page.status, page.chunk_count) for page in listed] == [
        (URL, "indexed", 2),
        (old_url, "indexed", 1),
        (pdf_url, "skipped", 0),
    ]
    counts = await page_repo.count_pages(agent.id)
    assert (counts.indexed, counts.skipped, counts.failed, counts.chunks) == (2, 1, 0, 3)

    assert await page_repo.delete_missing(agent.id, {URL, pdf_url}) == 1
    assert [page.url for page in await page_repo.list_pages(agent.id)] == [URL, pdf_url]
    # The old page's chunk went with it; another agent's pages are untouched.
    assert db.execute(text("SELECT count(*) FROM chunks")).scalar() == 2
    assert len(await page_repo.list_pages(other.id)) == 1
