"""POST /agents creates an agent from a URL and starts the import.
GET /agents/{agent_id} reads it back.

Anyone may create and try an agent without an account; the owner saves it to their
account at install (POST /agents/{agent_id}/claim). GET /agents lists the owner's.
"""

import logging
import uuid
from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from app.core.config import Settings
from app.features.accounts.app.dependencies import email_sender, optional_user, require_user
from app.features.accounts.domain.user import User
from app.features.accounts.usecases.ports import SendEmail
from app.features.agents.app.dependencies import agent_repo, managed_agent, settings, url_check
from app.features.agents.app.schemas import (
    AgentResponse,
    CreateAgentRequest,
    CreateAgentResponse,
    InstallEmailRequest,
    PageCounts,
    SettingsRequest,
)
from app.features.agents.domain.agent import Agent, AgentNotFoundError, AgentOwnedError
from app.features.agents.domain.agent_settings import InvalidSettingsError, SettingsChange
from app.features.agents.domain.install import install_snippet
from app.features.agents.domain.site_url import InvalidSiteUrl
from app.features.agents.usecases.change_settings import change_settings
from app.features.agents.usecases.create_agent import ImportNotQueuedError, create_agent
from app.features.agents.usecases.get_agent import get_agent
from app.features.agents.usecases.ownership import agents_of, claim_agent
from app.features.agents.usecases.ports import AgentRepo, CheckUrl
from app.features.agents.usecases.send_install_code import InvalidEmailError, send_install_code
from app.features.crawl.app.dependencies import page_repo
from app.features.crawl.usecases.count_pages import count_pages
from app.features.crawl.usecases.ports import PageRepo
from app.worker.app.dependencies import job_repo
from app.worker.usecases.ports import JobRepo

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/agents", tags=["agents"])


@router.post("", status_code=202, response_model=CreateAgentResponse)
async def create(
    body: CreateAgentRequest,
    agents: Annotated[AgentRepo, Depends(agent_repo)],
    jobs: Annotated[JobRepo, Depends(job_repo)],
    check_url: Annotated[CheckUrl, Depends(url_check)],
    config: Annotated[Settings, Depends(settings)],
    user: Annotated[User | None, Depends(optional_user)],
) -> CreateAgentResponse:
    """202: the agent exists and its import is queued. Poll GET /jobs/{job_id}."""
    try:
        created = await create_agent(agents, jobs, check_url, body.site_url, config.embedding_model)
    except InvalidSiteUrl as error:
        raise HTTPException(status_code=422, detail=str(error)) from None
    except ImportNotQueuedError:
        logger.exception("Could not queue the import for %s", body.site_url)
        raise HTTPException(
            status_code=503, detail="Couldn't start the import. Please try again."
        ) from None
    if user is not None:  # a signed-in owner's new agent is theirs at once
        await claim_agent(agents, created.agent.id, user.id)
    return CreateAgentResponse(agent_id=created.agent.id, job_id=created.job_id)


@router.get("", response_model=list[AgentResponse])
async def mine(
    agents: Annotated[AgentRepo, Depends(agent_repo)],
    pages: Annotated[PageRepo, Depends(page_repo)],
    user: Annotated[User, Depends(require_user)],
    config: Annotated[Settings, Depends(settings)],
) -> list[AgentResponse]:
    """The signed-in owner's agents, newest first."""
    owned = await agents_of(agents, user.id)
    return [await respond(agent, pages, user, config) for agent in owned]


@router.get("/{agent_id}", response_model=AgentResponse)
async def read(
    agent_id: uuid.UUID,
    agents: Annotated[AgentRepo, Depends(agent_repo)],
    pages: Annotated[PageRepo, Depends(page_repo)],
    user: Annotated[User | None, Depends(optional_user)],
    config: Annotated[Settings, Depends(settings)],
) -> AgentResponse:
    """The agent, with its page counts (through the crawl feature's count_pages)."""
    try:
        agent = await get_agent(agents, agent_id)
    except AgentNotFoundError:
        raise HTTPException(status_code=404, detail="Agent not found") from None
    return await respond(agent, pages, user, config)


@router.patch("/{agent_id}", response_model=AgentResponse)
async def customize(
    body: SettingsRequest,
    agent: Annotated[Agent, Depends(managed_agent)],
    agents: Annotated[AgentRepo, Depends(agent_repo)],
    pages: Annotated[PageRepo, Depends(page_repo)],
    user: Annotated[User | None, Depends(optional_user)],
    config: Annotated[Settings, Depends(settings)],
) -> AgentResponse:
    """Customize: change the name, colour, greeting, position or starter questions."""
    starters = tuple(body.starter_questions) if body.starter_questions is not None else None
    change = SettingsChange(body.name, body.color, body.greeting, body.position, starters)
    try:
        changed = await change_settings(agents, agent.id, change)
    except InvalidSettingsError as error:
        raise HTTPException(status_code=422, detail=str(error)) from None
    return await respond(changed, pages, user, config)


@router.post("/{agent_id}/install-email", status_code=202)
async def email_install_code(
    body: InstallEmailRequest,
    agent: Annotated[Agent, Depends(managed_agent)],
    user: Annotated[User, Depends(require_user)],
    config: Annotated[Settings, Depends(settings)],
    send: Annotated[SendEmail, Depends(email_sender)],
) -> dict:
    """Email the install line to the owner's developer (signed-in owners only)."""
    try:
        await send_install_code(send, agent, body.email, config.widget_url, config.api_url)
    except InvalidEmailError as error:
        raise HTTPException(status_code=422, detail=str(error)) from None
    return {"sent": True}


@router.post("/{agent_id}/claim", response_model=AgentResponse)
async def claim(
    agent_id: uuid.UUID,
    agents: Annotated[AgentRepo, Depends(agent_repo)],
    pages: Annotated[PageRepo, Depends(page_repo)],
    user: Annotated[User, Depends(require_user)],
    config: Annotated[Settings, Depends(settings)],
) -> AgentResponse:
    """Save the agent to the signed-in owner's account. 409 if it is someone else's."""
    try:
        agent = await claim_agent(agents, agent_id, user.id)
    except AgentNotFoundError:
        raise HTTPException(status_code=404, detail="Agent not found") from None
    except AgentOwnedError:
        raise HTTPException(
            status_code=409, detail="This agent belongs to another account."
        ) from None
    return await respond(agent, pages, user, config)


async def respond(
    agent: Agent, pages: PageRepo, user: User | None, config: Settings
) -> AgentResponse:
    counts = await count_pages(pages, agent.id)
    return AgentResponse(
        **(asdict(agent) | {"starter_questions": list(agent.starter_questions)}),
        install_snippet=install_snippet(config.widget_url, config.api_url, agent.id),
        pages=PageCounts(**asdict(counts)),
        claimed=agent.owner_id is not None,
        yours=user is not None and agent.owner_id == user.id,
    )
