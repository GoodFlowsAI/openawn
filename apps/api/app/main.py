"""OpenAwn API entry point.

Each feature in app/features/ has its own router. Register it here with one line,
for example: app.include_router(agents.router).
"""

from fastapi import FastAPI

app = FastAPI(title="OpenAwn API")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
