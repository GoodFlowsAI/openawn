"""The crawl_site job: the first import (POST /agents) and every re-sync
(POST /agents/{id}/resync) run it.

A failed attempt is retried by the worker (3 attempts in all). When the last attempt
fails, a first import marks the agent failed, so the owner isn't left watching
"importing"; an agent that was ready stays ready.
"""

import logging
from collections.abc import Callable

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import get_settings
from app.features.agents.repo.agent_repo import SqlAgentRepo
from app.features.crawl.app.agents_link import AgentsThroughUsecases
from app.features.crawl.domain.agent_site import UnknownAgentError
from app.features.crawl.repo.page_repo import SqlPageRepo
from app.features.crawl.usecases.import_site import import_site
from app.rag.embeddings.by_name import embedder_for
from app.rag.embeddings.embedder import Embedder
from app.rag.loaders.fetch import Fetcher
from app.rag.loaders.http_client import make_client
from app.worker.domain.job import Job
from app.worker.repo.job_repo import SqlJobRepo
from app.worker.usecases.ports import Handler
from app.worker.usecases.report_progress import report_progress

logger = logging.getLogger(__name__)

# Model name -> embedder. The app reads the key from the settings; tests pass the fake.
MakeEmbedder = Callable[[str], Embedder]


def embedder_from_settings(model_name: str) -> Embedder:
    return embedder_for(model_name, get_settings().embedding_api_key)


def crawl_site_handler(
    sessions: async_sessionmaker[AsyncSession],
    make_embedder: MakeEmbedder = embedder_from_settings,
    trusted_hosts: frozenset[str] = frozenset(),  # tests only: the fixture site on 127.0.0.1
) -> Handler:
    async def crawl_site(job: Job) -> None:
        if job.agent_id is None:
            raise ValueError("crawl_site needs an agent_id")
        agents = AgentsThroughUsecases(SqlAgentRepo(sessions))
        jobs = SqlJobRepo(sessions)

        async def report(progress: dict) -> None:
            await report_progress(jobs, job.id, progress)

        site = await agents.site_of(job.agent_id)
        if site is None:
            raise UnknownAgentError(job.agent_id)  # deleted since; its jobs go with it
        try:
            embedder = make_embedder(site.embedding_model)
            async with make_client(trusted_hosts) as client:
                fetcher = Fetcher(client, trusted_hosts)
                result = await import_site(
                    site, agents, SqlPageRepo(sessions), fetcher, embedder, report
                )
        except Exception:
            if job.attempts >= job.max_attempts:
                logger.warning("Import for agent %s failed for the last time", job.agent_id)
                await agents.give_up(job.agent_id)
            raise
        logger.info(
            "Imported agent %s: %s indexed, %s skipped, %s failed, %s removed",
            job.agent_id,
            result.pages_indexed,
            result.pages_skipped,
            result.pages_failed,
            result.pages_removed,
        )

    return crawl_site
