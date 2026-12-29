"""How the routes get their repos and the URL check. Tests swap them with
app.dependency_overrides."""

from app.core.config import Settings, get_settings
from app.core.database import SessionLocal
from app.features.agents.domain.site_url import InvalidSiteUrl
from app.features.agents.repo.agent_repo import SqlAgentRepo
from app.features.agents.usecases.ports import AgentRepo, CheckUrl
from app.rag.loaders.url_safety import UrlRefusedError, check_url_is_public


def agent_repo() -> AgentRepo:
    return SqlAgentRepo(SessionLocal)


def url_check() -> CheckUrl:
    return check_public_url


def settings() -> Settings:
    return get_settings()


async def check_public_url(url: str) -> None:
    """The loaders' SSRF check (DNS lookup included), with the agents' error."""
    try:
        await check_url_is_public(url)
    except UrlRefusedError as error:
        raise InvalidSiteUrl(str(error)) from error
