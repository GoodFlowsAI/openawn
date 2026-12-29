"""Read and change job rows directly, to check what the queue wrote."""

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session


def read_job(db: Session, job_id: int) -> dict[str, Any]:
    row = db.execute(
        text("""
            SELECT *,
                   extract(epoch FROM run_after - now()) AS seconds_until_due
            FROM jobs WHERE id = :id
        """),
        {"id": job_id},
    )
    return dict(row.mappings().one())


def set_last_heartbeat(db: Session, job_id: int, seconds_ago: int) -> None:
    db.execute(
        text(
            "UPDATE jobs SET heartbeat_at = now() - :seconds * interval '1 second' WHERE id = :id"
        ),
        {"id": job_id, "seconds": seconds_ago},
    )
    db.commit()
