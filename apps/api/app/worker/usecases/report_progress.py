"""Let a running job tell the progress screen how far it got.

Handlers keep their one-argument signature (Handler in ports.py): a handler that
reports progress is given a function that calls this with its own job id.
"""

from typing import Any

from app.worker.usecases.ports import JobRepo


async def report_progress(jobs: JobRepo, job_id: int, progress: dict[str, Any]) -> None:
    """Replaces the job's progress, for example {"stage": "importing", "pages_done": 37}."""
    await jobs.save_progress(job_id, progress)
