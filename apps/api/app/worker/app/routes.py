"""GET /jobs/{job_id}: the progress screen polls this while a site imports.

It lives in the worker because the worker owns the jobs table.
"""

from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from app.worker.app.dependencies import job_repo
from app.worker.app.schemas import JobStatusResponse
from app.worker.domain.job_status import JobNotFoundError
from app.worker.usecases.get_job_status import get_job_status
from app.worker.usecases.ports import JobRepo

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("/{job_id}", response_model=JobStatusResponse)
async def read_job(job_id: int, jobs: Annotated[JobRepo, Depends(job_repo)]) -> JobStatusResponse:
    try:
        status = await get_job_status(jobs, job_id)
    except JobNotFoundError:
        raise HTTPException(status_code=404, detail="Job not found") from None
    return JobStatusResponse(**asdict(status))
