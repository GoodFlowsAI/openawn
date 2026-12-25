"""Refuse URLs that would make us fetch from inside our own network.

Anyone can type a URL into OpenAwn, and the fetch runs inside our cloud. Without
this check a URL such as http://169.254.169.254/ (the cloud metadata server) or
http://localhost:8000/ would be fetched on their behalf. So the URL must be http
or https, and every address its host resolves to must be public. The fetcher runs
this check again on every redirect hop.
"""

import asyncio
import ipaddress
import socket
from urllib.parse import urlsplit


class UrlRefusedError(ValueError):
    """We won't fetch this URL. The message says why, in words an owner understands."""


async def check_url_is_public(url: str, trusted_hosts: frozenset[str] = frozenset()) -> None:
    """Raise UrlRefusedError unless the URL is http(s) and its host is public.

    trusted_hosts skips the address check for those exact host names. Only tests use it,
    for the fixture website on 127.0.0.1; it is always empty in the app.
    """
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https"):
        raise UrlRefusedError("Only http and https addresses can be imported")
    host = parts.hostname
    if not host:
        raise UrlRefusedError("The address has no host name")
    if parts.username or parts.password:
        raise UrlRefusedError("Addresses with a user name or password can't be imported")
    if host in trusted_hosts:
        return

    for address in await resolve(host):
        if not is_public(address):
            raise UrlRefusedError(f"{host} points to a private network address")


async def resolve(host: str) -> list[str]:
    """Every IP address the host name resolves to (an IP address resolves to itself)."""
    loop = asyncio.get_running_loop()
    try:
        infos = await loop.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except (socket.gaierror, UnicodeError) as error:
        raise UrlRefusedError(f"{host} could not be found") from error
    return sorted({info[4][0] for info in infos})


def is_public(address: str) -> bool:
    """True for an address on the public internet.

    False for private, loopback, link-local (169.254.x.x), shared (100.64.x.x),
    multicast, reserved and unspecified addresses, in IPv4 and IPv6.
    """
    ip = ipaddress.ip_address(address.split("%")[0])  # drop an IPv6 zone such as %eth0
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return ip.is_global and not (ip.is_multicast or ip.is_reserved or ip.is_unspecified)
