"""How the routes get their repos and the URL check. Tests swap them with
app.dependency_overrides."""

import uuid
from typing import Annotated

from fastapi import Depends, HTTPException

from app.core.config import Settings, get_settings
from app.core.database import SessionLocal
from app.features.accounts.app.dependencies import optional_user
from app.features.accounts.domain.user import User
from app.features.agents.domain.agent import Agent, AgentAccessError, AgentNotFoundError
from app.features.agents.domain.site_url import InvalidSiteUrl
from app.features.agents.repo.agent_repo import SqlAgentRepo
from app.features.agents.usecases.ownership import agent_to_manage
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


async def managed_agent(
    agent_id: uuid.UUID,
    agents: Annotated[AgentRepo, Depends(agent_repo)],
    user: Annotated[User | None, Depends(optional_user)],
) -> Agent:
    """For routes that change an agent or read its private data: 404 if there is no
    such agent, 403 if it belongs to another account."""
    try:
        return await agent_to_manage(agents, agent_id, user.id if user else None)
    except AgentNotFoundError:
        raise HTTPException(status_code=404, detail="Agent not found") from None
    except AgentAccessError:
        raise HTTPException(
            status_code=403, detail="This agent belongs to another account."
        ) from None
