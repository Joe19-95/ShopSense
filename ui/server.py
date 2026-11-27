"""Serve the M1 lab alongside the existing ShopSense API."""
from contextvars import ContextVar
import json
from pathlib import Path

from fastapi import HTTPException
from pydantic import BaseModel, Field, ValidationError
from starlette.applications import Starlette
from starlette.routing import Mount
from starlette.staticfiles import StaticFiles

from capstone.agents.intake_agent import triage_refund_ticket
from capstone.api.main import app as capstone_app
from capstone.llm import client
from capstone.observability.learning import learning_steps
from capstone.settings import Settings
from litellm import RateLimitError, Timeout

from ui.dashboard import measure_completion
from ui.demo_account import demo_app, serve_demo_chat

web = Starlette(routes=[
    Mount("/", app=StaticFiles(directory=Path(__file__).parent / "dist", html=True)),
])
counts: ContextVar[list[int] | None] = ContextVar("counts", default=None)
client.completion = measure_completion(client.completion, counts)


class TriageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=10_000)
    expected_order_ref: str = Field(min_length=1, max_length=100)


@capstone_app.get("/api/ui/status")
def status():
    return {"connected": True}


@capstone_app.post("/api/ui/triage")
def triage(request: TriageRequest):
    if not request.message.strip() or not request.expected_order_ref.strip():
        raise HTTPException(422, detail="Enter a message and an expected order reference.")
    try:
        settings = Settings()
    except ValidationError as error:
        raise HTTPException(503, detail="The classification service is not configured.") from error
    try:
        return triage_refund_ticket(request.message, request.expected_order_ref.strip(), settings)
    except (ValidationError, client.EmptyModelResponseError) as error:
        raise HTTPException(502, detail="The model returned an invalid ticket.") from error
    except RateLimitError as error:
        raise HTTPException(503, detail="The model provider is temporarily unavailable.") from error
    except Timeout as error:
        raise HTTPException(504, detail="The model timed out.") from error


async def app(scope, receive, send):
    if scope["type"] != "http":
        return await capstone_app(scope, receive, send)
    if scope["path"] == "/api/demo/chat":
        return await serve_demo_chat(scope, receive, send, capstone_app)
    if scope["path"].startswith("/api/demo/"):
        return await demo_app(scope, receive, send)
    if not scope["path"].startswith("/api/") and scope["path"] not in {"/health", "/chat"}:
        return await web(scope, receive, send)

    show_flow = scope["path"] == "/api/ui/chat-flow"
    if show_flow:
        scope = {**scope, "path": "/chat", "raw_path": b"/chat"}

    counter = [0]
    token = counts.set(counter)
    steps = [] if show_flow else None
    flow_token = learning_steps.set(steps)

    async def with_call_count(event):
        if event["type"] == "http.response.start":
            headers = [*event["headers"], (b"x-llm-calls", str(counter[0]).encode())]
            if steps is not None:
                headers.append((b"x-shopsense-flow", json.dumps(steps, separators=(",", ":")).encode()))
            event["headers"] = headers
        await send(event)

    try:
        await capstone_app(scope, receive, with_call_count)
    finally:
        learning_steps.reset(flow_token)
        counts.reset(token)
