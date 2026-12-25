"""The visitor's chat, called by the widget from the customer's website.

GET  /agents/{agent_id}/widget  the widget's name, colour and greeting
POST /agents/{agent_id}/chat    ask a question; the answer streams back as
                                server-sent events (see sse.py)

Public: no sign-in. Limits per visitor, IP and agent guard the owner's bill.
"""

import hashlib
import uuid
from dataclasses import asdict
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse

from app.features.chat.app.dependencies import chat_agents, chat_repo, make_answer_model, search
from app.features.chat.app.schemas import AskBody, WidgetSettingsResponse
from app.features.chat.app.sse import as_sse
from app.features.chat.domain.chat_agent import UnknownAgentError
from app.features.chat.domain.limits import RateLimitedError
from app.features.chat.domain.question import EmptyQuestionError
from app.features.chat.usecases.get_widget_settings import get_widget_settings
from app.features.chat.usecases.ports import ChatAgents, ChatRepo, MakeAnswerModel, Search
from app.features.chat.usecases.start_turn import Visitor, start_turn
from app.features.chat.usecases.stream_reply import stream_reply

router = APIRouter(prefix="/agents/{agent_id}", tags=["chat"])


@router.get("/widget", response_model=WidgetSettingsResponse)
async def widget_settings(
    agent_id: uuid.UUID, request: Request, agents: Annotated[ChatAgents, Depends(chat_agents)]
) -> WidgetSettingsResponse:
    """Also how an agent goes live: the browser names the page's site in Origin."""
    page = request.headers.get("origin") or request.headers.get("referer") or ""
    try:
        settings = await get_widget_settings(agent_id, agents, urlsplit(page).hostname)
    except UnknownAgentError as error:
        raise HTTPException(404, "No such agent") from error
    return WidgetSettingsResponse(
        **(asdict(settings) | {"starter_questions": list(settings.starter_questions)})
    )


@router.post("/chat")
async def chat(
    agent_id: uuid.UUID,
    body: AskBody,
    request: Request,
    agents: Annotated[ChatAgents, Depends(chat_agents)],
    repo: Annotated[ChatRepo, Depends(chat_repo)],
    finder: Annotated[Search, Depends(search)],
    make_model: Annotated[MakeAnswerModel, Depends(make_answer_model)],
) -> StreamingResponse:
    visitor = Visitor(body.visitor_id, ip_hash(request))
    try:
        turn = await start_turn(
            agent_id, body.question, body.conversation_id, visitor, agents, repo
        )
    except UnknownAgentError as error:
        raise HTTPException(404, "No such agent") from error
    except EmptyQuestionError as error:
        raise HTTPException(422, str(error)) from error
    except RateLimitedError as error:
        raise HTTPException(429, str(error)) from error

    events = stream_reply(turn, finder, make_model, repo)
    return StreamingResponse(
        as_sse(turn.conversation_id, events),
        media_type="text/event-stream",
        # no-transform and X-Accel-Buffering: proxies must pass each piece on at once.
        headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"},
    )


def ip_hash(request: Request) -> str:
    """A hash of the visitor's IP, for the hourly limit. The IP itself is never stored.

    uvicorn reads the client from X-Forwarded-For only when the request comes from
    an address in FORWARDED_ALLOW_IPS (default 127.0.0.1). Behind Cloud Run's front
    end, the deploy sets it to "*"; exposed directly, it stays off, so a visitor
    can't fake their IP.
    """
    ip = request.client.host if request.client else "unknown"
    return hashlib.sha256(ip.encode()).hexdigest()[:32]
