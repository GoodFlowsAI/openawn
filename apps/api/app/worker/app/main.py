"""Start the worker: plug the real queue and handlers into the loops.

Run it with `make worker`, or `uv run python -m app.worker` in apps/api.
"""

import asyncio
import logging
import os
import signal
import socket

from app.core.database import SessionLocal, engine
from app.worker.app.handlers import HANDLERS
from app.worker.app.runner import run_worker
from app.worker.repo.job_repo import SqlJobRepo

logger = logging.getLogger(__name__)


def main() -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    asyncio.run(run())


async def run() -> None:
    # Ctrl+C locally, SIGTERM from Cloud Run: stop taking jobs, finish the running ones.
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    loop.add_signal_handler(signal.SIGINT, stop.set)
    loop.add_signal_handler(signal.SIGTERM, stop.set)

    worker_id = f"{socket.gethostname()}-{os.getpid()}"
    logger.info("Worker %s started; job kinds: %s", worker_id, sorted(HANDLERS) or "none yet")
    await run_worker(SqlJobRepo(SessionLocal), HANDLERS, worker_id, stop)
    await engine.dispose()
    logger.info("Worker %s stopped", worker_id)
