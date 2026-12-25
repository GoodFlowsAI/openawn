"""Save a visitor's details and queue the email to the owner (sent within a minute
by the worker, so a slow email service never slows the widget)."""

import uuid
from datetime import datetime, timedelta

from app.features.leads.domain.lead import (
    PER_AGENT,
    PER_VISITOR,
    Lead,
    LeadsRateLimitedError,
    clean_details,
)
from app.features.leads.usecases.ports import LeadAgents, LeadRepo, QueueLeadEmail


class UnknownAgentError(LookupError):
    pass


async def capture_lead(
    agents: LeadAgents,
    leads: LeadRepo,
    queue_email: QueueLeadEmail,
    agent_id: uuid.UUID,
    visitor_id: str,
    conversation_id: uuid.UUID | None,
    name: str,
    phone: str | None,
    email: str | None,
    question: str | None,
    now: datetime,
) -> Lead:
    if await agents.get(agent_id) is None:
        raise UnknownAgentError(agent_id)
    details = clean_details(name, phone, email, question)
    by_visitor, by_agent = await leads.counts_since(agent_id, visitor_id, now - timedelta(hours=1))
    if by_visitor >= PER_VISITOR or by_agent >= PER_AGENT:
        raise LeadsRateLimitedError(agent_id)
    lead = await leads.add(agent_id, visitor_id, conversation_id, details)
    await queue_email(agent_id, lead.id)
    return lead
