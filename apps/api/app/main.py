"""OpenAwn API entry point.

Each feature in app/features/ has its own router. Register it here with one line.
"""

import os

from fastapi import FastAPI

from app.features.agents.app import routes as agents
from app.features.crawl.app import routes as crawl
from app.worker.app import routes as jobs

app = FastAPI(title="OpenAwn API")
app.include_router(agents.router)
app.include_router(crawl.router)
app.include_router(jobs.router)


@app.get("/health")
def health() -> dict[str, str]:
    # APP_VERSION is the commit the running image was built from; the deploy checks it.
    return {"status": "ok", "version": os.environ.get("APP_VERSION", "dev")}
