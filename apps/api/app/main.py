"""OpenAwn API entry point.

Each feature in app/features/ has its own router. Register it here with one line.
"""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.features.accounts.app import routes as accounts
from app.features.agents.app import routes as agents
from app.features.chat.app import owner_routes as dashboard
from app.features.chat.app import routes as chat
from app.features.crawl.app import routes as crawl
from app.features.leads.app import routes as leads
from app.worker.app import routes as jobs

app = FastAPI(title="OpenAwn API")
# The widget calls the chat routes from every customer's website. No cookies are
# sent (allow_credentials is off), so any origin is safe for now. Sign-in (cookies)
# will need its own, narrower rule for the dashboard's origin.
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "POST"], allow_headers=["*"]
)
app.include_router(accounts.router)
app.include_router(agents.router)
app.include_router(chat.router)
app.include_router(dashboard.router)
app.include_router(crawl.router)
app.include_router(leads.router)
app.include_router(jobs.router)


@app.get("/health")
def health() -> dict[str, str]:
    # APP_VERSION is the commit the running image was built from; the deploy checks it.
    return {"status": "ok", "version": os.environ.get("APP_VERSION", "dev")}
