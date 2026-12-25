"""How the API gets the job queue. Tests swap it with app.dependency_overrides."""

from app.core.database import SessionLocal
from app.worker.repo.job_repo import SqlJobRepo
from app.worker.usecases.ports import JobRepo


def job_repo() -> JobRepo:
    return SqlJobRepo(SessionLocal)
