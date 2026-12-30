"""The worker's job: email the owner about one lead, once."""

import logging
import uuid
from collections.abc import Callable
from datetime import datetime

from app.features.leads.domain.lead_email import lead_email
from app.features.leads.usecases.ports import LeadAgents, LeadRepo, SendEmail

logger = logging.getLogger(__name__)


async def email_lead(
    agents: LeadAgents,
    leads: LeadRepo,
    send_email: SendEmail,
    leads_url_for: Callable[[uuid.UUID], str],
    lead_id: uuid.UUID,
    now: datetime,
) -> bool:
    """True when an email went out. A lead on an agent nobody has saved yet (the
    owner's own test chat) has no one to email."""
    lead = await leads.get(lead_id)
    if lead is None or lead.emailed_at is not None:
        return False  # deleted with its agent, or a retried job that already sent it
    agent = await agents.get(lead.agent_id)
    if agent is None or agent.owner_email is None:
        logger.info("Lead %s not emailed: the agent has no owner yet", lead_id)
        return False
    subject, text = lead_email(agent.name, agent.site_host, lead, leads_url_for(lead.agent_id))
    await send_email(agent.owner_email, subject, text)
    await leads.mark_emailed(lead_id, now)
    return True


async def leads_of(leads: LeadRepo, agent_id: uuid.UUID) -> list:
    return await leads.for_agent(agent_id)
