import pytest

from app.rag.loaders.url_safety import UrlRefusedError, check_url_is_public, is_public

pytestmark = pytest.mark.anyio


@pytest.mark.parametrize(
    "address",
    [
        "10.0.0.1",
        "172.16.5.4",
        "192.168.1.1",
        "127.0.0.1",
        "169.254.169.254",  # the cloud metadata server
        "100.64.0.1",  # shared address space
        "0.0.0.0",
        "224.0.0.1",  # multicast
        "::1",
        "fe80::1",
        "fc00::1",
        "::ffff:127.0.0.1",  # IPv4 loopback written as IPv6
    ],
)
def test_private_addresses_are_not_public(address: str) -> None:
    assert not is_public(address)


@pytest.mark.parametrize("address", ["8.8.8.8", "93.184.215.14", "2001:4860:4860::8888"])
def test_internet_addresses_are_public(address: str) -> None:
    assert is_public(address)


@pytest.mark.parametrize(
    ("url", "reason"),
    [
        ("ftp://example.com/", "Only http and https"),
        ("file:///etc/passwd", "Only http and https"),
        ("http://", "no host name"),
        ("http://[your-site]/x", "not valid"),
        ("http://user:secret@8.8.8.8/", "user name or password"),
        ("http://localhost:8000/", "private network address"),
        ("http://169.254.169.254/latest/meta-data/", "private network address"),
        ("http://10.1.2.3/", "private network address"),
        ("http://[::1]/", "private network address"),
    ],
)
async def test_refuses_urls_we_must_not_fetch(url: str, reason: str) -> None:
    with pytest.raises(UrlRefusedError, match=reason):
        await check_url_is_public(url)


async def test_accepts_a_public_address() -> None:
    # An IP address resolves to itself, so this needs no DNS.
    await check_url_is_public("https://8.8.8.8/fees")


async def test_trusted_hosts_skip_the_address_check() -> None:
    await check_url_is_public("http://127.0.0.1:8123/", trusted_hosts=frozenset({"127.0.0.1"}))


async def test_trusting_one_host_does_not_trust_another_name_for_it() -> None:
    with pytest.raises(UrlRefusedError):
        await check_url_is_public("http://localhost/", trusted_hosts=frozenset({"127.0.0.1"}))
