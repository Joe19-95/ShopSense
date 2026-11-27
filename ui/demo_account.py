"""Local, read-only demo account backed by ShopSense's synthetic order data."""

import json
from hmac import compare_digest
from secrets import token_urlsafe

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from starlette.responses import JSONResponse

from capstone.tools.executor import execute_tool
from capstone.tools.repository import load_orders


DEMO_CUSTOMER = "KW-C-00246"
COOKIE = "shopsense_demo"
_SESSION_TOKEN = token_urlsafe(32)


def is_local(request: Request) -> bool:
    loopback = {"127.0.0.1", "::1", "localhost"}
    return (
        request.client is not None
        and request.client.host in loopback
        and request.url.hostname in loopback
    )


def local_only(request: Request) -> None:
    if not is_local(request):
        raise HTTPException(404)


demo_app = FastAPI(
    docs_url=None, redoc_url=None, openapi_url=None, dependencies=[Depends(local_only)]
)


@demo_app.middleware("http")
async def disable_caching(request: Request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


def is_signed_in(request: Request) -> bool:
    return compare_digest(request.cookies.get(COOKIE, "").encode(), _SESSION_TOKEN.encode())


@demo_app.get("/api/demo/session")
def session(request: Request) -> dict:
    if not is_signed_in(request):
        return {"signed_in": False}
    orders = [
        {"order_ref": order["order_ref"], "status": order["status"]}
        for order in load_orders()
        if order.get("customer_ref") == DEMO_CUSTOMER
    ]
    return {"signed_in": True, "orders": orders}


@demo_app.post("/api/demo/session")
def sign_in(request: Request, response: Response) -> dict:
    response.set_cookie(
        COOKIE, _SESSION_TOKEN, httponly=True, samesite="strict",
        secure=request.url.scheme == "https", max_age=3600, path="/api/demo",
    )
    return {"signed_in": True}


@demo_app.delete("/api/demo/session")
def sign_out(response: Response) -> dict:
    response.delete_cookie(COOKIE, httponly=True, samesite="strict", path="/api/demo")
    return {"signed_in": False}


@demo_app.get("/api/demo/orders/{order_ref}/tracking")
def track(request: Request, order_ref: str) -> dict:
    if not is_signed_in(request):
        raise HTTPException(401, detail="Sign in to the demo account to track a sample order.")
    return demo_tracking(order_ref)


def demo_tracking(order_ref: str) -> dict:
    result = execute_tool(
        name="get_shipments",
        arguments_json=json.dumps({"order_ref": order_ref}),
        authenticated_customer_ref=DEMO_CUSTOMER,
    )
    if not result["ok"]:
        raise HTTPException(404, detail={
            "code": "order_not_found", "message": "No matching demo order was found.",
        })
    return {
        "order_ref": order_ref,
        "shipments": [
            {key: shipment.get(key) for key in ("carrier", "tracking_id", "last_scan", "last_scan_at")}
            for shipment in result["data"]
        ],
    }


def tracking_answer(order_ref: str | None) -> str:
    if order_ref is None:
        return "Include an order number from My demo orders, or select Track beside an order."
    shipments = demo_tracking(order_ref)["shipments"]
    if not shipments:
        return f"No shipment has been recorded for {order_ref} yet."
    lines = [
        " · ".join(str(value) for value in shipment.values() if value)
        for shipment in shipments
    ]
    return "\n".join([f"Tracking {order_ref}", *lines])


async def serve_demo_chat(scope, receive, send, chat_app):
    request = Request(scope)
    if not is_local(request):
        return await JSONResponse({"detail": "Not found"}, status_code=404)(scope, receive, send)
    if not is_signed_in(request):
        return await JSONResponse({"detail": {
            "code": "authentication_required", "message": "Sign in to the demo account and try again.",
        }}, status_code=401)(scope, receive, send)
    chat_scope = {
        **scope, "path": "/chat", "raw_path": b"/chat",
        "state": {**scope.get("state", {}), "demo_track_order": tracking_answer},
    }
    return await chat_app(chat_scope, receive, send)
