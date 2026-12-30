"""Leads through the real routes, the worker's job and Postgres."""

import uuid
from collections.abc import AsyncIterator

import httpx2
import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.features.leads.app.jobs import lead_email_handler
from app.main import app
from app.worker.domain.job import Job

pytestmark = pytest.mark.anyio
LEAD = {
    "visitor_id": "visitor-123",
    "name": "Asha",
    "phone": "+91 98765 43210",
    "question": "Hostel?",
}


@pytest.fixture
async def client(db: Session) -> AsyncIterator[httpx2.AsyncClient]:
    transport = httpx2.ASGITransport(app=app)
    async with httpx2.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


def add_agent(db: Session, owner_email: str | None = None) -> uuid.UUID:
    owner = None
    if owner_email:
        owner = db.execute(
            text("INSERT INTO users (email) VALUES (:email) RETURNING id"), {"email": owner_email}
        ).scalar_one()
    agent_id = db.execute(
        text(
            "INSERT INTO agents (site_url, embedding_model, name, owner_id)"
            " VALUES ('https://www.amrita.edu/', 'fake/1024', 'Amrita', :owner) RETURNING id"
        ),
        {"owner": owner},
    ).scalar_one()
    db.commit()
    return agent_id


async def test_a_lead_is_saved_and_its_email_queued(
    client: httpx2.AsyncClient, db: Session
) -> None:
    agent_id = add_agent(db)
    response = await client.post(f"/agents/{agent_id}/leads", json=LEAD)
    assert response.status_code == 201

    job = db.execute(text("SELECT kind, payload->>'lead_id' FROM jobs")).one()
    assert job == ("lead_email", response.json()["id"])
    [lead] = (await client.get(f"/agents/{agent_id}/leads")).json()
    assert (lead["name"], lead["phone"], lead["question"], lead["emailed_at"]) == (
        "Asha", "+91 98765 43210", "Hostel?", None,
    )  # fmt: skip


async def test_bad_leads(client: httpx2.AsyncClient, db: Session) -> None:
    agent_id = add_agent(db)
    no_contact = {"visitor_id": "visitor-123", "name": "Asha"}
    assert (await client.post(f"/agents/{agent_id}/leads", json=no_contact)).status_code == 422
    assert (await client.post(f"/agents/{uuid.uuid4()}/leads", json=LEAD)).status_code == 404
    for _ in range(5):
        assert (await client.post(f"/agents/{agent_id}/leads", json=LEAD)).status_code == 201
    assert (await client.post(f"/agents/{agent_id}/leads", json=LEAD)).status_code == 429


async def test_only_the_owner_sees_the_leads(client: httpx2.AsyncClient, db: Session) -> None:
    agent_id = add_agent(db, owner_email="owner@example.com")
    assert (await client.post(f"/agents/{agent_id}/leads", json=LEAD)).status_code == 201
    assert (await client.get(f"/agents/{agent_id}/leads")).status_code == 403


async def test_the_owner_gets_one_email_per_lead(client: httpx2.AsyncClient, db: Session) -> None:
    sent: list[tuple[str, str, str]] = []

    async def send(to: str, subject: str, body: str) -> None:
        sent.append((to, subject, body))

    owned, unclaimed = add_agent(db, owner_email="owner@example.com"), add_agent(db)
    handler = lead_email_handler(SessionLocal, send)
    for agent_id in (owned, unclaimed):
        lead_id = (await client.post(f"/agents/{agent_id}/leads", json=LEAD)).json()["id"]
        job = Job(1, "lead_email", agent_id, {"lead_id": lead_id}, 1, 3)
        await handler(job)
        await handler(job)  # a retried job doesn't email twice

    [(to, subject, body)] = sent
    assert (to, subject) == ("owner@example.com", "New lead from Amrita: Asha")
    assert "amrita.edu" in body and f"/a/{owned}/leads" in body
