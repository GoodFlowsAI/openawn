"""POST /agents/{agent_id}/resync starts a re-sync.
GET /agents/{agent_id}/pages lists the agent's pages.

No sign-in yet (weeks 3 and 4), like /agents.
"""

import uuid
from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from app.features.agents.app.dependencies import managed_agent
from app.features.crawl.app.dependencies import agents_port, page_repo
from app.features.crawl.app.schemas import PageResponse, ResyncResponse
from app.features.crawl.domain.agent_site import UnknownAgentError
from app.features.crawl.usecases.list_pages import list_pages
from app.features.crawl.usecases.ports import Agents, PageRepo
from app.features.crawl.usecases.resync_site import resync_site
from app.worker.app.dependencies import job_repo
from app.worker.usecases.ports import JobRepo

router = APIRouter(prefix="/agents/{agent_id}", tags=["crawl"])


@router.post(
    "/resync",
    status_code=202,
    response_model=ResyncResponse,
    dependencies=[Depends(managed_agent)],  # 403 for someone else's agent
)
async def resync(
    agent_id: uuid.UUID,
    agents: Annotated[Agents, Depends(agents_port)],
    jobs: Annotated[JobRepo, Depends(job_repo)],
) -> ResyncResponse:
    """202 with the job id. A second click while one runs returns the same job."""
    try:
        job_id = await resync_site(agents, jobs, agent_id)
    except UnknownAgentError:
        raise HTTPException(status_code=404, detail="Agent not found") from None
    return ResyncResponse(job_id=job_id)


@router.get("/pages", response_model=list[PageResponse])
async def pages(
    agent_id: uuid.UUID,
    agents: Annotated[Agents, Depends(agents_port)],
    pages: Annotated[PageRepo, Depends(page_repo)],
) -> list[PageResponse]:
    try:
        summaries = await list_pages(agents, pages, agent_id)
    except UnknownAgentError:
        raise HTTPException(status_code=404, detail="Agent not found") from None
    return [PageResponse(**asdict(summary)) for summary in summaries]
