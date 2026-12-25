"""POST /agents creates an agent from a URL and starts the import.
GET /agents/{agent_id} reads it back.

No sign-in yet: owners and sign-in arrive with the dashboard (weeks 3 and 4).
"""

import logging
import uuid
from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from app.core.config import Settings
from app.features.agents.app.dependencies import agent_repo, settings, url_check
from app.features.agents.app.schemas import (
    AgentResponse,
    CreateAgentRequest,
    CreateAgentResponse,
    PageCounts,
)
from app.features.agents.domain.agent import AgentNotFoundError
from app.features.agents.domain.site_url import InvalidSiteUrl
from app.features.agents.usecases.create_agent import ImportNotQueuedError, create_agent
from app.features.agents.usecases.get_agent import get_agent
from app.features.agents.usecases.ports import AgentRepo, CheckUrl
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
    return CreateAgentResponse(agent_id=created.agent.id, job_id=created.job_id)


@router.get("/{agent_id}", response_model=AgentResponse)
async def read(
    agent_id: uuid.UUID,
    agents: Annotated[AgentRepo, Depends(agent_repo)],
    pages: Annotated[PageRepo, Depends(page_repo)],
) -> AgentResponse:
    """The agent, with its page counts (through the crawl feature's count_pages)."""
    try:
        agent = await get_agent(agents, agent_id)
    except AgentNotFoundError:
        raise HTTPException(status_code=404, detail="Agent not found") from None
    counts = await count_pages(pages, agent_id)
    return AgentResponse(**asdict(agent), pages=PageCounts(**asdict(counts)))
