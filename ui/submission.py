"""Serve the customer-facing application with the original ShopSense API."""
from pathlib import Path

from starlette.applications import Starlette
from starlette.routing import Mount
from starlette.staticfiles import StaticFiles

from capstone.api.main import app as capstone_app
from ui.demo_account import demo_app, serve_demo_chat

support_path = Path(__file__).parent / "dist" / "support"
if not support_path.is_dir():
    support_path = Path(__file__).parent.parent / "dist" / "support"
customer_site = Starlette(routes=[Mount("/", app=StaticFiles(directory=support_path, html=True))])


async def app(scope, receive, send):
    if scope["type"] == "http" and scope["path"] == "/api/demo/chat":
        return await serve_demo_chat(scope, receive, send, capstone_app)
    if scope["type"] == "http" and scope["path"].startswith("/api/demo/"):
        return await demo_app(scope, receive, send)
    if scope["type"] != "http" or scope["path"] in {"/health", "/chat", "/api/v1/tickets/classify"}:
        return await capstone_app(scope, receive, send)
    return await customer_site(scope, receive, send)
