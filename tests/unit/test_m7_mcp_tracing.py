import asyncio
from contextlib import asynccontextmanager, contextmanager
from types import SimpleNamespace

from capstone.mcp import client


class FakeObservation:
    def __init__(self):
        self.updates = []

    def update(self, **kwargs):
        self.updates.append(kwargs)


class FakeSession:
    async def call_tool(self, name, arguments):
        assert name == "get_order"
        assert arguments == {"order_ref": "ORDER-A"}

        return SimpleNamespace(
            isError=False,
            structuredContent={
                "status": "found",
                "order_ref": "ORDER-A",
            },
        )


def test_m7_mcp_call_creates_tool_observation(monkeypatch):
    captured = {}

    @contextmanager
    def fake_trace(name):
        observation = FakeObservation()

        captured["name"] = name
        captured["observation"] = observation

        yield observation

    @asynccontextmanager
    async def fake_session(*args, **kwargs):
        yield FakeSession()

    monkeypatch.setattr(
        client,
        "trace_mcp_tool",
        fake_trace,
    )

    monkeypatch.setattr(
        client,
        "_open_session",
        fake_session,
    )

    result = asyncio.run(
        client._call_tool(
            "get_order",
            {"order_ref": "ORDER-A"},
            "CUSTOMER-A",
        )
    )

    assert result["status"] == "found"

    assert captured["name"] == "get_order"

    assert captured["observation"].updates == [
        {
            "output": {
                "status": "found",
            }
        }
    ]
