"""Try an API call again when the provider is busy (429) or briefly down (5xx).

Waits 1, 2, 4 and 8 seconds (or what the Retry-After header asks, up to 60 s),
then gives up. Any other error (400 bad request, 401 bad key) fails at once:
trying again can't fix it.
"""

import asyncio
from collections.abc import Awaitable, Callable

import httpx2

RETRY_STATUSES = {429, 500, 502, 503, 504}
WAITS_SECONDS = [1, 2, 4, 8]
MAX_RETRY_AFTER_SECONDS = 60

Sleep = Callable[[float], Awaitable[None]]


async def send_with_retries(
    send: Callable[[], Awaitable[httpx2.Response]], sleep: Sleep = asyncio.sleep
) -> httpx2.Response:
    """Returns the last response; the caller checks its status."""
    for wait in WAITS_SECONDS:
        try:
            response = await send()
        except httpx2.TransportError:  # timeout, connection refused or reset
            await sleep(wait)
            continue
        if response.status_code not in RETRY_STATUSES:
            return response
        await sleep(retry_after(response) or wait)
    return await send()  # last try: its answer, good or bad, goes back to the caller


def retry_after(response: httpx2.Response) -> float | None:
    value = response.headers.get("retry-after", "")
    if value.isdigit():
        return min(float(value), MAX_RETRY_AFTER_SECONDS)
    return None
