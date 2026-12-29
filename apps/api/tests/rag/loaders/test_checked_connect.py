"""The address we connect to is the address we checked."""

import pytest

from app.rag.loaders import url_safety
from app.rag.loaders.fetch import Fetcher
from app.rag.loaders.http_client import make_client
from app.rag.loaders.url_safety import UrlRefusedError
from tests.rag.fixture_site import page, serve

pytestmark = pytest.mark.anyio


def fake_dns(monkeypatch: pytest.MonkeyPatch, answers: dict[str, list[list[str]]]) -> None:
    """Each host answers its lists in turn, then keeps giving the last one."""

    async def resolve(host: str) -> list[str]:
        lists = answers[host]
        return lists.pop(0) if len(lists) > 1 else lists[0]

    monkeypatch.setattr(url_safety, "resolve", resolve)


async def test_the_client_itself_refuses_a_private_address() -> None:
    with serve({"/": page("Internal")}) as site:
        async with make_client() as client:
            with pytest.raises(UrlRefusedError, match="private network address"):
                await client.get(site.url)
        assert site.requests == []


async def test_a_name_that_turns_private_after_the_check_is_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_dns(monkeypatch, {"rebind.example": [["8.8.8.8"], ["127.0.0.1"]]})
    with serve({"/": page("Internal")}) as site:
        async with make_client() as client:
            url = site.url.replace("127.0.0.1", "rebind.example")
            result = await Fetcher(client).fetch_page(url, site_url=None)
        assert result.status == "failed"
        assert "private network address" in result.reason
        assert site.requests == []


async def test_a_name_two_libraries_spell_differently_is_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Python's own lookup turns ß into ss; the HTTP client keeps it, so they are two hosts.
    fake_dns(
        monkeypatch,
        {
            "strasse.example": [["8.8.8.8"]],
            "straße.example": [["8.8.8.8"]],
            "xn--strae-oqa.example": [["127.0.0.1"]],
        },
    )
    with serve({"/": page("Internal")}) as site:
        async with make_client() as client:
            url = site.url.replace("127.0.0.1", "straße.example")
            result = await Fetcher(client).fetch_page(url, site_url=None)
        assert result.status == "failed"
        assert "private network address" in result.reason
        assert site.requests == []


async def test_tries_the_next_address_and_keeps_the_site_name(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Nothing listens on 127.0.0.2, so the first address refuses the connection.
    fake_dns(monkeypatch, {"shop.example": [["127.0.0.2", "127.0.0.1"]]})
    with serve({"/": page("Shop")}) as site:
        async with make_client(trusted_hosts=frozenset({"shop.example"})) as client:
            response = await client.get(site.url.replace("127.0.0.1", "shop.example"))
        assert response.status_code == 200
        assert site.headers[0]["Host"].startswith("shop.example")
