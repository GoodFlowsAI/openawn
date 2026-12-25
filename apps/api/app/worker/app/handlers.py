"""Which handler runs each kind of job.

Each feature keeps its handlers in its own app/jobs.py and adds them here.
"""

from app.core.database import SessionLocal
from app.features.agents.usecases.create_agent import CRAWL_SITE_JOB
from app.features.crawl.app.jobs import crawl_site_handler
from app.features.leads.app.jobs import lead_email_handler
from app.features.leads.app.links import LEAD_EMAIL_JOB
from app.worker.usecases.ports import Handler

HANDLERS: dict[str, Handler] = {
    CRAWL_SITE_JOB: crawl_site_handler(SessionLocal),
    LEAD_EMAIL_JOB: lead_email_handler(SessionLocal),
}
