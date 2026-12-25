"""The lead_email job: tell the owner about a new lead. Retried by the worker when
the email service fails; a lead is emailed once (emailed_at)."""

import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import get_settings
from app.core.email import send_email
from app.features.accounts.repo.account_repo import SqlAccountRepo
from app.features.agents.repo.agent_repo import SqlAgentRepo
from app.features.leads.app.links import AgentsThroughUsecases
from app.features.leads.repo.lead_repo import SqlLeadRepo
from app.features.leads.usecases.email_lead import email_lead
from app.features.leads.usecases.ports import SendEmail
from app.worker.domain.job import Job
from app.worker.usecases.ports import Handler


def lead_email_handler(
    sessions: async_sessionmaker[AsyncSession], send: SendEmail | None = None
) -> Handler:
    async def run(job: Job) -> None:
        settings = get_settings()

        async def send_with_settings(to: str, subject: str, text: str) -> None:
            await send_email(settings, to, subject, text)

        await email_lead(
            AgentsThroughUsecases(SqlAgentRepo(sessions), SqlAccountRepo(sessions)),
            SqlLeadRepo(sessions),
            send or send_with_settings,
            lambda agent_id: f"{settings.app_url}/a/{agent_id}/leads",
            uuid.UUID(job.payload["lead_id"]),
            datetime.now(UTC),
        )

    return run
