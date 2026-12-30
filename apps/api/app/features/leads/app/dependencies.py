"""How the leads routes get their ports. Tests swap them with app.dependency_overrides."""

from app.core.database import SessionLocal
from app.features.accounts.repo.account_repo import SqlAccountRepo
from app.features.agents.repo.agent_repo import SqlAgentRepo
from app.features.leads.app.links import AgentsThroughUsecases, queue_through_worker
from app.features.leads.repo.lead_repo import SqlLeadRepo
from app.features.leads.usecases.ports import LeadAgents, LeadRepo, QueueLeadEmail
from app.worker.repo.job_repo import SqlJobRepo


def lead_agents() -> LeadAgents:
    return AgentsThroughUsecases(SqlAgentRepo(SessionLocal), SqlAccountRepo(SessionLocal))


def lead_repo() -> LeadRepo:
    return SqlLeadRepo(SessionLocal)


def queue_lead_email() -> QueueLeadEmail:
    return queue_through_worker(SqlJobRepo(SessionLocal))
