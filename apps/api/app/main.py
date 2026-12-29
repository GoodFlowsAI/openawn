"""OpenAwn API entry point.

Each feature in app/features/ has its own router. Register it here with one line,
for example: app.include_router(agents.router).
"""

import os

from fastapi import FastAPI

app = FastAPI(title="OpenAwn API")


@app.get("/health")
def health() -> dict[str, str]:
    # APP_VERSION is the commit the running image was built from; the deploy checks it.
    return {"status": "ok", "version": os.environ.get("APP_VERSION", "dev")}
