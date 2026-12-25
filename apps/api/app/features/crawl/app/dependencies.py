"""How the crawl routes get their repos. Tests swap them with app.dependency_overrides."""

from app.core.database import SessionLocal
from app.features.agents.repo.agent_repo import SqlAgentRepo
from app.features.crawl.app.agents_link import AgentsThroughUsecases
from app.features.crawl.repo.chunk_search import SqlChunkSearch
from app.features.crawl.repo.page_repo import SqlPageRepo
from app.features.crawl.usecases.ports import Agents, ChunkSearch, PageRepo


def agents_port() -> Agents:
    return AgentsThroughUsecases(SqlAgentRepo(SessionLocal))


def page_repo() -> PageRepo:
    return SqlPageRepo(SessionLocal)


def chunk_search() -> ChunkSearch:
    return SqlChunkSearch(SessionLocal)
