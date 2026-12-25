"""Sign-in and agent ownership through the real routes and Postgres. Email and Google
are fakes: the email lands in a list, Google answers from a fixed profile."""

import re
import uuid
from collections.abc import AsyncIterator

import httpx2
import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.features.accounts.app.dependencies import email_sender, google, settings
from app.features.accounts.domain.user import GoogleProfile, SignInFailedError
from app.main import app

pytestmark = pytest.mark.anyio
CONFIG = Settings(
    database_url="unused",
    embedding_model="fake/1024",
    app_url="http://app.test",
    api_url="http://api.test",
)
ASHA = GoogleProfile("Asha@Example.com", True, "Asha")


class FakeGoogle:
    def __init__(self, profile: GoogleProfile) -> None:
        self.answer = profile

    def sign_in_url(self, state: str) -> str:
        return f"https://google.test/auth?state={state}"

    async def profile(self, code: str) -> GoogleProfile:
        if code != "good-code":
            raise SignInFailedError("bad code")
        return self.answer


@pytest.fixture
def outbox() -> list[tuple[str, str, str]]:
    return []


@pytest.fixture
async def client(db: Session, outbox: list) -> AsyncIterator[httpx2.AsyncClient]:
    async def send(to: str, subject: str, body: str) -> None:
        outbox.append((to, subject, body))

    app.dependency_overrides[settings] = lambda: CONFIG
    app.dependency_overrides[email_sender] = lambda: send
    app.dependency_overrides[google] = lambda: FakeGoogle(ASHA)
    transport = httpx2.ASGITransport(app=app)
    async with httpx2.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


def link_in(outbox: list) -> str:
    """The path of the sign-in link in the last email."""
    [link] = re.findall(r"http://api\.test(/auth/email/verify\?\S+)", outbox[-1][2])
    return link


async def sign_in(client: httpx2.AsyncClient, outbox: list, email: str) -> None:
    await client.post("/auth/email", json={"email": email})
    assert (await client.get(link_in(outbox))).status_code == 303


async def test_an_email_link_signs_in_once(client: httpx2.AsyncClient, outbox: list) -> None:
    response = await client.post(
        "/auth/email", json={"email": " Owner@Example.com ", "next": "/a/1/install"}
    )
    assert response.status_code == 202
    assert outbox[0][0] == "owner@example.com"

    first = await client.get(link_in(outbox))
    assert (first.status_code, first.headers["location"]) == (303, "http://app.test/a/1/install")
    assert "httponly" in first.headers["set-cookie"].lower()
    assert (await client.get("/auth/me")).json()["email"] == "owner@example.com"

    again = await client.get(link_in(outbox))
    assert again.headers["location"] == "http://app.test/a/1/install?signin=expired"


async def test_an_expired_link_is_refused(
    client: httpx2.AsyncClient, outbox: list, db: Session
) -> None:
    await client.post("/auth/email", json={"email": "owner@example.com"})
    db.execute(text("UPDATE login_links SET expires_at = now() - interval '1 minute'"))
    db.commit()

    response = await client.get(link_in(outbox))
    assert response.headers["location"].endswith("signin=expired")
    assert (await client.get("/auth/me")).status_code == 401


async def test_links_cannot_send_owners_to_another_site(
    client: httpx2.AsyncClient, outbox: list
) -> None:
    await client.post("/auth/email", json={"email": "owner@example.com", "next": "//evil.example"})
    assert (await client.get(link_in(outbox))).headers["location"] == "http://app.test/"


async def test_five_emails_an_hour_per_address(client: httpx2.AsyncClient) -> None:
    for _ in range(5):
        assert (
            await client.post("/auth/email", json={"email": "a@example.com"})
        ).status_code == 202
    assert (await client.post("/auth/email", json={"email": "a@example.com"})).status_code == 429
    assert (await client.post("/auth/email", json={"email": "not-an-email"})).status_code == 422


async def test_google_sign_in(client: httpx2.AsyncClient) -> None:
    start = await client.get("/auth/google/start", params={"next": "/a/1/install"})
    state = re.search(r"state=(\S+)", start.headers["location"]).group(1)

    back = await client.get("/auth/google/callback", params={"code": "good-code", "state": state})
    assert back.headers["location"] == "http://app.test/a/1/install"
    assert (await client.get("/auth/me")).json() | {"id": None} == {
        "id": None,
        "email": "asha@example.com",
        "name": "Asha",
    }


async def test_google_needs_our_own_state_and_a_verified_email(client: httpx2.AsyncClient) -> None:
    await client.get("/auth/google/start")
    forged = await client.get(
        "/auth/google/callback", params={"code": "good-code", "state": "other"}
    )
    assert forged.headers["location"] == "http://app.test/?signin=failed"

    app.dependency_overrides[google] = lambda: FakeGoogle(
        GoogleProfile("x@example.com", False, None)
    )
    start = await client.get("/auth/google/start")
    state = re.search(r"state=(\S+)", start.headers["location"]).group(1)
    unverified = await client.get(
        "/auth/google/callback", params={"code": "good-code", "state": state}
    )
    assert unverified.headers["location"].endswith("signin=failed")
    assert (await client.get("/auth/me")).status_code == 401


async def test_sign_out(client: httpx2.AsyncClient, outbox: list) -> None:
    await sign_in(client, outbox, "owner@example.com")
    assert (await client.post("/auth/logout")).status_code == 204
    assert (await client.get("/auth/me")).status_code == 401


async def test_the_owner_saves_an_agent_and_nobody_else_can_manage_it(
    client: httpx2.AsyncClient, outbox: list, db: Session
) -> None:
    agent_id = db.execute(
        text(
            "INSERT INTO agents (site_url, embedding_model)"
            " VALUES ('https://a.example/', 'fake/1024') RETURNING id"
        )
    ).scalar_one()
    db.commit()
    path = f"/agents/{agent_id}"

    assert (await client.post(f"{path}/claim")).status_code == 401
    await sign_in(client, outbox, "owner@example.com")
    claimed = (await client.post(f"{path}/claim")).json()
    assert (claimed["claimed"], claimed["yours"]) == (True, True)
    assert [agent["id"] for agent in (await client.get("/agents")).json()] == [str(agent_id)]

    await client.post("/auth/logout")
    anonymous = (await client.get(path)).json()
    assert (anonymous["claimed"], anonymous["yours"]) == (True, False)
    assert (await client.post(f"{path}/resync")).status_code == 403

    await sign_in(client, outbox, "someone@example.com")
    assert (await client.post(f"{path}/claim")).status_code == 409
    assert (await client.post(f"{path}/resync")).status_code == 403
    assert (await client.get("/agents")).json() == []
    assert (await client.post(f"/agents/{uuid.uuid4()}/claim")).status_code == 404
