"""Chat events as server-sent events, the format the widget reads.

event: start      data: {"conversation_id": "..."}
event: token      data: {"text": "..."}          (many)
event: sources    data: {"sources": [{"url": "...", "title": "..."}]}
event: not_sure   data: {}
event: error      data: {"message": "..."}
event: done       data: {}
"""

import json
import uuid
from collections.abc import AsyncIterator
from dataclasses import asdict
from typing import Any

from app.features.chat.usecases.stream_reply import ChatEvent, Failed
from app.rag.answer.events import NotSure, Sources, Token


def frame(name: str, data: dict[str, Any]) -> str:
    return f"event: {name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


async def as_sse(
    conversation_id: uuid.UUID, events: AsyncIterator[ChatEvent]
) -> AsyncIterator[str]:
    yield frame("start", {"conversation_id": str(conversation_id)})
    async for event in events:
        if isinstance(event, Token):
            yield frame("token", {"text": event.text})
        elif isinstance(event, Sources):
            yield frame("sources", {"sources": [asdict(s) for s in event.sources]})
        elif isinstance(event, NotSure):
            yield frame("not_sure", {})
        elif isinstance(event, Failed):
            yield frame("error", {"message": event.message})
    yield frame("done", {})
