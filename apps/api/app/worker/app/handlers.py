"""Which handler runs each kind of job.

Each feature keeps its handlers in its own app/jobs.py and adds them here,
for example "crawl_site" from features/crawl/app/jobs.py (PR 6).
"""

from app.worker.usecases.ports import Handler

HANDLERS: dict[str, Handler] = {}
