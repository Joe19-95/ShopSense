import asyncio

from pathlib import Path
from tempfile import TemporaryDirectory, gettempdir
from unittest.mock import patch
from uuid import uuid4

from scripts import demo_m6_team as demo

from capstone.settings import Settings
from capstone.mcp import client
from capstone.tools import repository
from capstone.observability.logging import configure_logging
from capstone.observability.tracing import (
    build_langfuse_client,
    build_langfuse_handler,
    trace_request,
)


async def main():
    configure_logging()

    settings = Settings()
    langfuse = build_langfuse_client(settings)
    handler = build_langfuse_handler(langfuse)

    if langfuse is None or handler is None:
        raise RuntimeError("Langfuse credentials are missing.")

    index = Path(gettempdir()) / "shopsense-m4-qdrant-demo"

    if not index.exists():
        raise SystemExit("Run python scripts/build_index.py first.")

    original_builder = demo.build_refund_graph

    def traced_builder(*args, **kwargs):
        return original_builder(*args, **kwargs).with_config({
            "callbacks": [handler],
            "run_name": "m7-full-team-workflow",
        })

    request_id = f"REQ-M7-FULL-{uuid4().hex[:8]}"

    try:
        with TemporaryDirectory(prefix="shopsense-m7-") as directory:
            root = Path(directory)

            demo.prepare_business_data(root)

            with (
                patch.object(client, "PROJECT_ROOT", root),
                patch.object(repository, "PROJECT_ROOT", root),
                patch.object(demo, "build_refund_graph", traced_builder),
            ):
                with trace_request(
                    client=langfuse,
                    request_id=request_id,
                    session_id="SESSION-M7-FULL-DEMO",
                    user_id="CUSTOMER-SYNTHETIC-A",
                ):
                    await demo.run_refund(
                        root / "approve",
                        "approve",
                        settings,
                        index,
                    )

        print("Trace request:", request_id)
        print("M7 full-team traced workflow: PASSED")

    finally:
        langfuse.flush()
        print("Langfuse telemetry flushed.")


if __name__ == "__main__":
    asyncio.run(main())
