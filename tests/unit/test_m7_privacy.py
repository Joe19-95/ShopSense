import pytest

from types import SimpleNamespace
from langfuse.types import (
    MaskOtelSpansParams,
    OtelSpanIdentifier,
)

from capstone.observability.tracing import mask_trace_io


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (
            "(Interrupt(value='PRIVATE_ORDER_DETAILS'),)",
            "paused_for_approval",
        ),
        (
            "Provider error: SECRET_API_KEY",
            "details_redacted",
        ),
    ],
)
def test_trace_masks_sensitive_payloads(status, expected):
    status_key = "langfuse.observation.status_message"

    attributes = {
        "langfuse.observation.input": "PRIVATE_CUSTOMER_MESSAGE",
        "langfuse.observation.output": "PRIVATE_ORDER_DETAILS",
        status_key: status,
        "langfuse.observation.model.name": "gemini/test-model",
        "langfuse.observation.usage_details": '{"total": 500}',
        "langfuse.observation.cost_details": '{"total": 0.001}',
    }

    identifier = OtelSpanIdentifier(
        trace_id="1" * 32,
        span_id="2" * 16,
    )

    result = mask_trace_io(
        params=MaskOtelSpansParams(
            spans={
                identifier: SimpleNamespace(
                    attributes=attributes
                )
            }
        )
    )

    patch = result.span_patches[identifier]

    exported = dict(attributes)

    for key in patch.delete_attributes:
        exported.pop(key, None)

    exported.update(patch.set_attributes)

    assert exported == {
        status_key: expected,
        "langfuse.observation.model.name": "gemini/test-model",
        "langfuse.observation.usage_details": '{"total": 500}',
        "langfuse.observation.cost_details": '{"total": 0.001}',
    }


@pytest.mark.parametrize(
    ("scope", "events", "description", "expected"),
    [
        ("langfuse-sdk", [], None, True),
        ("langfuse-sdk", ["PRIVATE_EXCEPTION"], None, False),
        ("langfuse-sdk", [], "SECRET_API_KEY", False),
        ("unknown-library", [], None, False),
    ],
)
def test_safe_span_export_filter(
    scope, events, description, expected
):
    from capstone.observability.tracing import should_export_safe_span

    span = SimpleNamespace(
        instrumentation_scope=SimpleNamespace(name=scope),
        events=events,
        status=SimpleNamespace(description=description),
    )

    assert should_export_safe_span(span) is expected
