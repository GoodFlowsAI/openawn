"""Pages and their chunks on Postgres (tables from migration 0001).

save_page is one transaction per page: the page row is inserted or updated by
(agent_id, url), then its chunks are replaced. A search never sees a page with
half of its new chunks.
"""

import uuid

from sqlalchemy import delete, func, insert, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.features.crawl.domain.page import INDEXED, PageToSave
from app.features.crawl.domain.page_list import PageCounts, PageSummary
from app.features.crawl.repo.tables import ChunkRow, PageRow


class SqlPageRepo:
    """Implements usecases/ports.py PageRepo."""

    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self.sessions = sessions

    async def saved_hashes(self, agent_id: uuid.UUID) -> dict[str, str]:
        async with self.sessions() as session:
            result = await session.execute(
                select(PageRow.url, PageRow.content_hash).where(
                    PageRow.agent_id == agent_id,
                    PageRow.status == INDEXED,
                    PageRow.chunk_count > 0,
                    PageRow.content_hash.is_not(None),
                )
            )
            return {url: content_hash for url, content_hash in result.all()}

    async def save_page(self, agent_id: uuid.UUID, page: PageToSave) -> None:
        values = {
            "agent_id": agent_id,
            "url": page.url,
            "title": page.title,
            "status": page.status,
            "reason": page.reason,
            "http_status": page.http_status,
            "sitemap_lastmod": page.sitemap_lastmod,
            "content": page.content,
            "content_hash": page.content_hash,
            "fetched_at": func.now(),
        }
        if not page.unchanged:
            values["chunk_count"] = len(page.chunks)
        statement = pg_insert(PageRow).values(**values)
        statement = statement.on_conflict_do_update(
            index_elements=[PageRow.agent_id, PageRow.url],
            set_={name: statement.excluded[name] for name in values if name != "agent_id"},
        ).returning(PageRow.id)

        async with self.sessions.begin() as session:
            page_id = await session.scalar(statement)
            if page.unchanged:
                return
            await session.execute(delete(ChunkRow).where(ChunkRow.page_id == page_id))
            if page.chunks:
                await session.execute(
                    insert(ChunkRow),
                    [
                        {
                            "agent_id": agent_id,
                            "page_id": page_id,
                            "position": chunk.position,
                            "url": page.url,
                            "title": page.title or page.url,
                            "heading": chunk.heading,
                            "content": chunk.content,
                            "token_count": chunk.token_count,
                            "embedding": chunk.embedding,
                        }
                        for chunk in page.chunks
                    ],
                )

    async def delete_missing(self, agent_id: uuid.UUID, keep_urls: set[str]) -> int:
        # Chunks go with their page (ON DELETE CASCADE).
        async with self.sessions.begin() as session:
            result = await session.execute(
                delete(PageRow)
                .where(PageRow.agent_id == agent_id, PageRow.url.not_in(keep_urls))
                .returning(PageRow.id)
            )
            return len(result.all())

    async def list_pages(self, agent_id: uuid.UUID) -> list[PageSummary]:
        async with self.sessions() as session:
            result = await session.execute(
                select(
                    PageRow.url,
                    PageRow.title,
                    PageRow.status,
                    PageRow.reason,
                    PageRow.http_status,
                    PageRow.chunk_count,
                    PageRow.fetched_at,
                )
                .where(PageRow.agent_id == agent_id)
                .order_by(PageRow.created_at, PageRow.url)
            )
            return [PageSummary(**row._asdict()) for row in result.all()]

    async def count_pages(self, agent_id: uuid.UUID) -> PageCounts:
        async with self.sessions() as session:
            result = await session.execute(
                select(PageRow.status, func.count(), func.sum(PageRow.chunk_count))
                .where(PageRow.agent_id == agent_id)
                .group_by(PageRow.status)
            )
            rows = {status: (count, chunks or 0) for status, count, chunks in result.all()}
        return PageCounts(
            indexed=rows.get("indexed", (0, 0))[0],
            skipped=rows.get("skipped", (0, 0))[0],
            failed=rows.get("failed", (0, 0))[0],
            chunks=sum(chunks for _, chunks in rows.values()),
        )
