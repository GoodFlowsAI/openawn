"""A Fetcher for the fixture site: 127.0.0.1 is trusted, every other host is checked."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from app.rag.loaders.fetch import MAX_BYTES, TIMEOUT_SECONDS, Fetcher
from app.rag.loaders.http_client import make_client


@asynccontextmanager
async def fixture_fetcher(
    timeout_seconds: float = TIMEOUT_SECONDS, max_bytes: int = MAX_BYTES, concurrency: int = 8
) -> AsyncIterator[Fetcher]:
    trusted_hosts = frozenset({"127.0.0.1"})
    async with make_client(trusted_hosts) as client:
        yield Fetcher(
            client,
            trusted_hosts=trusted_hosts,
            timeout_seconds=timeout_seconds,
            max_bytes=max_bytes,
            concurrency=concurrency,
        )
