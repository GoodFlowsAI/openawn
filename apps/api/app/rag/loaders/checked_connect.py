"""Connect only to addresses we have just checked.

Checking a URL and then letting the HTTP client look the name up again leaves a gap: the
second answer can be a private address (DNS rebinding), or the client can even look up a
different name (http://straße.example is strasse.example to one library and
xn--strae-oqa.example to another). So the check lives here, where the connection is made:
the name is looked up once, every address must be public, and we connect to one of those.
The Host header and the TLS certificate check still use the site's own name.
"""

from collections.abc import Iterable

import httpcore2
import httpx2

from app.rag.loaders.url_safety import public_addresses

# Per address, so one that doesn't answer leaves time to try the next.
CONNECT_SECONDS = 5.0


class CheckedBackend(httpcore2.AsyncNetworkBackend):
    def __init__(self, trusted_hosts: frozenset[str] = frozenset()) -> None:
        self.trusted_hosts = trusted_hosts  # tests only; see url_safety.py
        self.network = httpcore2.AutoBackend()

    async def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,
        local_address: str | None = None,
        socket_options: Iterable | None = None,
    ) -> httpcore2.AsyncNetworkStream:
        """Raises UrlRefusedError when the host has a private address."""
        failure: Exception | None = None
        for address in await public_addresses(host, self.trusted_hosts):
            try:
                return await self.network.connect_tcp(
                    address,
                    port,
                    timeout=min(timeout or CONNECT_SECONDS, CONNECT_SECONDS),
                    local_address=local_address,
                    socket_options=socket_options,
                )
            except (httpcore2.ConnectError, httpcore2.ConnectTimeout) as error:
                failure = error
        raise failure or httpcore2.ConnectError(f"{host} has no address")


def checked_transport(trusted_hosts: frozenset[str] = frozenset()) -> httpx2.AsyncHTTPTransport:
    """httpx2's own transport, with our backend making its connections.

    httpx2 has no setting for the backend, so we replace its connection pool. The tests in
    test_checked_connect.py fail if an upgrade ever stops using it.
    """
    transport = httpx2.AsyncHTTPTransport()
    transport._pool = httpcore2.AsyncConnectionPool(
        ssl_context=httpx2.create_ssl_context(),
        max_connections=100,
        max_keepalive_connections=20,
        keepalive_expiry=5.0,
        network_backend=CheckedBackend(trusted_hosts),
    )
    return transport
