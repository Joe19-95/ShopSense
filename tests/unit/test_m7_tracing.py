from contextlib import contextmanager

from capstone.observability.tracing import trace_request


class FakeLangfuse:
    def __init__(self):
        self.calls = []

    @contextmanager
    def start_as_current_observation(self, **kwargs):
        self.calls.append(kwargs)
        yield {"fake": "observation"}


def test_m7_trace_request_creates_safe_root_observation():
    client = FakeLangfuse()

    with trace_request(
        client=client,
        request_id="REQ-M7-001",
        session_id="THREAD-M7-001",
        user_id="CUSTOMER-SYNTHETIC-A",
    ) as observation:
        assert observation == {"fake": "observation"}

    assert len(client.calls) == 1

    call = client.calls[0]

    assert call["name"] == "shopsense-refund-request"
    assert call["as_type"] == "span"

    assert call["metadata"] == {
        "request_id": "REQ-M7-001",
        "session_id": "THREAD-M7-001",
        "user_id": "CUSTOMER-SYNTHETIC-A",
    }


def test_m7_trace_request_is_noop_when_langfuse_disabled():
    with trace_request(
        client=None,
        request_id="REQ-M7-002",
        session_id="THREAD-M7-002",
        user_id="CUSTOMER-SYNTHETIC-B",
    ) as observation:
        assert observation is None
