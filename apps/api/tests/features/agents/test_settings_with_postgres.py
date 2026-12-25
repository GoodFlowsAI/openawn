"""Customize, going live, the install email and the dashboard's chat lists, through
the real routes and Postgres."""

import uuid
from collections.abc import AsyncIterator

import httpx2
import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.features.accounts.app.dependencies import email_sender, settings
from app.main import app
from tests.features.accounts.test_sign_in_with_postgres import CONFIG, sign_in

pytestmark = pytest.mark.anyio


@pytest.fixture
def outbox() -> list[tuple[str, str, str]]:
    return []


@pytest.fixture
async def client(db: Session, outbox: list) -> AsyncIterator[httpx2.AsyncClient]:
    async def send(to: str, subject: str, body: str) -> None:
        outbox.append((to, subject, body))

    app.dependency_overrides[settings] = lambda: CONFIG
    app.dependency_overrides[email_sender] = lambda: send
    transport = httpx2.ASGITransport(app=app)
    async with httpx2.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


def add_agent(db: Session) -> uuid.UUID:
    agent_id = db.execute(
        text(
            "INSERT INTO agents (site_url, embedding_model, name, status)"
            " VALUES ('https://www.amrita.edu/', 'fake/1024', 'Amrita', 'ready') RETURNING id"
        )
    ).scalar_one()
    db.commit()
    return agent_id


async def test_customize_changes_the_widget(client: httpx2.AsyncClient, db: Session) -> None:
    agent_id = add_agent(db)
    change = {"name": "Amrita Help", "color": "#1a3d7c", "greeting": "Namaste! Ask away.",
              "position": "left", "starter_questions": ["Fees?", "Hostel?"]}  # fmt: skip
    response = await client.patch(f"/agents/{agent_id}", json=change)
    assert response.status_code == 200
    assert response.json()["color"] == "#1A3D7C"
    assert f'data-agent="{agent_id}"' in response.json()["install_snippet"]

    widget = (await client.get(f"/agents/{agent_id}/widget")).json()
    assert widget == {
        "name": "Amrita Help",
        "site_host": "amrita.edu",
        "greeting": "Namaste! Ask away.",
        "color": "#1A3D7C",
        "position": "left",
        "starter_questions": ["Fees?", "Hostel?"],
    }
    bad = await client.patch(f"/agents/{agent_id}", json={"color": "red"})
    assert bad.status_code == 422


async def test_the_agent_goes_live_on_its_own_site_only(
    client: httpx2.AsyncClient, db: Session
) -> None:
    agent_id = add_agent(db)
    path = f"/agents/{agent_id}"
    await client.get(f"{path}/widget", headers={"origin": "http://localhost:8080"})
    assert (await client.get(path)).json()["live_at"] is None

    await client.get(f"{path}/widget", headers={"origin": "https://www.amrita.edu"})
    assert (await client.get(path)).json()["live_at"] is not None


async def test_only_the_owner_customizes_once_saved(
    client: httpx2.AsyncClient, db: Session, outbox: list
) -> None:
    agent_id = add_agent(db)
    path = f"/agents/{agent_id}"
    assert (
        await client.post(f"{path}/install-email", json={"email": "dev@amrita.edu"})
    ).status_code == 401

    await sign_in(client, outbox, "owner@amrita.edu")
    await client.post(f"{path}/claim")
    assert (
        await client.post(f"{path}/install-email", json={"email": "dev@amrita.edu"})
    ).status_code == 202
    to, subject, body = outbox[-1]
    assert (to, subject) == ("dev@amrita.edu", "Add the Amrita chat assistant to amrita.edu")
    assert f'data-agent="{agent_id}"' in body

    await client.post("/auth/logout")
    assert (await client.patch(path, json={"name": "Mine now"})).status_code == 403
    assert (await client.get(f"{path}/conversations")).status_code == 403


async def test_the_dashboard_lists_chats_and_counts(
    client: httpx2.AsyncClient, db: Session
) -> None:
    agent_id, other_agent = add_agent(db), add_agent(db)
    conversation = db.execute(
        text(
            "INSERT INTO conversations (agent_id, visitor_id, ip_hash)"
            " VALUES (:a, 'v1', 'h') RETURNING id"
        ),
        {"a": agent_id},
    ).scalar_one()
    messages = [
        ("user", "Fees?", "[]", False),
        (
            "assistant",
            "500 a term [1].",
            '[{"url": "https://www.amrita.edu/fees", "title": "Fees"}]',
            False,
        ),
        ("user", "Hostel for pets?", "[]", False),
        ("assistant", "", "[]", True),
    ]
    for role, content, sources, not_sure in messages:
        db.execute(
            text(
                "INSERT INTO messages (conversation_id, agent_id, role, content, sources, not_sure)"
                " VALUES (:c, :a, :role, :content, CAST(:sources AS jsonb), :not_sure)"
            ),
            {"c": conversation, "a": agent_id, "role": role, "content": content,
             "sources": sources, "not_sure": not_sure},
        )  # fmt: skip
    db.commit()

    [summary] = (await client.get(f"/agents/{agent_id}/conversations")).json()
    assert (summary["questions"], summary["not_sure"], summary["first_question"]) == (2, 1, "Fees?")
    stats = (await client.get(f"/agents/{agent_id}/stats")).json()
    assert stats == {"conversations": 1, "questions": 2, "answered_with_source": 1, "not_sure": 1}
    chat = (await client.get(f"/agents/{agent_id}/conversations/{conversation}")).json()
    assert [m["role"] for m in chat] == ["user", "assistant", "user", "assistant"]
    assert chat[1]["sources"][0]["title"] == "Fees"
    assert (
        await client.get(f"/agents/{other_agent}/conversations/{conversation}")
    ).status_code == 404
