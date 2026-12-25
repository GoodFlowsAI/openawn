"""POST /agents/{agent_id}/leads: the widget sends a visitor's details (public, like
the chat). GET /agents/{agent_id}/leads: the owner's list."""

import uuid
from dataclasses import asdict
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from app.features.agents.app.dependencies import managed_agent
from app.features.agents.domain.agent import Agent
from app.features.leads.app.dependencies import lead_agents, lead_repo, queue_lead_email
from app.features.leads.app.schemas import LeadCreated, LeadRequest, LeadResponse
from app.features.leads.domain.lead import InvalidLeadError, LeadsRateLimitedError
from app.features.leads.usecases.capture_lead import UnknownAgentError, capture_lead
from app.features.leads.usecases.email_lead import leads_of
from app.features.leads.usecases.ports import LeadAgents, LeadRepo, QueueLeadEmail

router = APIRouter(prefix="/agents/{agent_id}/leads", tags=["leads"])


@router.post("", status_code=201, response_model=LeadCreated)
async def create(
    agent_id: uuid.UUID,
    body: LeadRequest,
    agents: Annotated[LeadAgents, Depends(lead_agents)],
    leads: Annotated[LeadRepo, Depends(lead_repo)],
    queue_email: Annotated[QueueLeadEmail, Depends(queue_lead_email)],
) -> LeadCreated:
    try:
        lead = await capture_lead(
            agents,
            leads,
            queue_email,
            agent_id,
            body.visitor_id,
            body.conversation_id,
            body.name,
            body.phone,
            body.email,
            body.question,
            datetime.now(UTC),
        )
    except UnknownAgentError:
        raise HTTPException(status_code=404, detail="Agent not found") from None
    except InvalidLeadError as error:
        raise HTTPException(status_code=422, detail=str(error)) from None
    except LeadsRateLimitedError:
        raise HTTPException(
            status_code=429, detail="Too many requests. Please try later."
        ) from None
    return LeadCreated(id=lead.id)


@router.get("", response_model=list[LeadResponse])
async def list_leads(
    agent: Annotated[Agent, Depends(managed_agent)],
    leads: Annotated[LeadRepo, Depends(lead_repo)],
) -> list[LeadResponse]:
    return [LeadResponse(**asdict(lead)) for lead in await leads_of(leads, agent.id)]
