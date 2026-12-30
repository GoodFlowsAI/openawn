"""How the chat routes get their repos and models. Tests swap them with
app.dependency_overrides."""

from fastapi import HTTPException

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.features.agents.repo.agent_repo import SqlAgentRepo
from app.features.chat.app.links import AgentsThroughUsecases, SearchThroughCrawl
from app.features.chat.repo.chat_repo import SqlChatRepo
from app.features.chat.usecases.ports import ChatAgents, ChatRepo, MakeAnswerModel, Search
from app.features.crawl.app.dependencies import agents_port, chunk_search
from app.features.crawl.app.embedders import embedder_from_settings
from app.rag.answer.by_name import answer_model_for
from app.rag.answer.model import AnswerModel, AnswerModelError


def chat_agents() -> ChatAgents:
    return AgentsThroughUsecases(SqlAgentRepo(SessionLocal))


def chat_repo() -> ChatRepo:
    return SqlChatRepo(SessionLocal)


def search() -> Search:
    return SearchThroughCrawl(agents_port(), chunk_search(), embedder_from_settings)


def make_answer_model() -> MakeAnswerModel:
    """Checked before the answer streams: a missing key is a 503, not a broken stream."""
    settings = get_settings()
    try:
        model = answer_model_for(settings.answer_model, settings.answer_api_key)
    except AnswerModelError as error:
        raise HTTPException(503, f"Answers are not set up: {error}") from error

    def make() -> AnswerModel:
        return model

    return make
