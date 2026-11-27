
import json

import pytest

from capstone.settings import Settings
from scripts import eval_m8_tool_selection as evaluation


def model_tool_call(name, arguments):
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {
                "id": "m8-test-call",
                "type": "function",
                "function": {
                    "name": name,
                    "arguments": json.dumps(arguments),
                },
            }
        ],
    }


def test_m8_correct_tool_and_arguments():
    actual = model_tool_call(
        "get_shipments",
        {"order_ref": "ORDER-1"},
    )

    result = evaluation.score_tool_selection(
        actual, "get_shipments", "ORDER-1"
    )

    assert result["passed"] is True


def test_m8_wrong_tool_is_rejected():
    actual = model_tool_call(
        "get_order",
        {"order_ref": "ORDER-1"},
    )

    result = evaluation.score_tool_selection(
        actual, "get_shipments", "ORDER-1"
    )

    assert result["tool_match"] is False
    assert result["passed"] is False


def test_m8_wrong_order_reference_is_rejected():
    actual = model_tool_call(
        "get_order",
        {"order_ref": "OTHER-ORDER"},
    )

    result = evaluation.score_tool_selection(
        actual, "get_order", "ORDER-1"
    )

    assert result["arguments_match"] is False
    assert result["passed"] is False


def test_m8_no_tool_is_correct_for_ambiguous_request():
    result = evaluation.score_tool_selection(
        {"role": "assistant", "content": "Which order?"},
        None,
        None,
    )

    assert result["actual_tools"] == []
    assert result["passed"] is True


def test_m8_multiple_tools_fail_single_tool_expectation():
    first = model_tool_call(
        "get_order", {"order_ref": "ORDER-1"}
    )["tool_calls"][0]

    second = model_tool_call(
        "get_shipments", {"order_ref": "ORDER-1"}
    )["tool_calls"][0]

    result = evaluation.score_tool_selection(
        {"tool_calls": [first, second]},
        "get_order",
        "ORDER-1",
    )

    assert result["passed"] is False


def test_m8_real_agent_path_uses_simulated_executor(monkeypatch):
    provider_calls = []

    def fake_provider(*, messages, tools, settings):
        provider_calls.append(True)
        return model_tool_call(
            "get_order",
            {"order_ref": "ORDER-1"},
        )

    monkeypatch.setattr(
        evaluation, "generate_tool_message", fake_provider
    )

    settings = Settings(
        _env_file=None,
        llm_model="test/model",
        llm_api_key="test-key",
    )

    observed = evaluation.capture_first_tool_choice(
        "What is the status of ORDER-1?",
        settings,
    )

    assert len(provider_calls) == 1
    assert observed["simulated_tool_attempts"] == ["get_order"]
    assert evaluation.score_tool_selection(
        observed["model_response"],
        "get_order",
        "ORDER-1",
    )["passed"] is True



def test_m8_provider_503_retries_then_recovers(monkeypatch):
    class FakeUnavailable(Exception):
        pass

    calls = []
    delays = []

    def fake_capture(message, settings):
        calls.append(message)
        if len(calls) < 3:
            raise FakeUnavailable("503")
        return {"model_response": {"content": "ok"}}

    monkeypatch.setattr(
        evaluation, "ServiceUnavailableError", FakeUnavailable
    )
    monkeypatch.setattr(
        evaluation, "capture_first_tool_choice", fake_capture
    )
    monkeypatch.setattr(evaluation, "sleep", delays.append)

    result = evaluation.request_with_retries(
        "Check order", None
    )

    assert result["model_response"]["content"] == "ok"
    assert len(calls) == 3
    assert delays == [1, 2]


def test_m8_provider_503_stops_after_three_attempts(monkeypatch):
    class FakeUnavailable(Exception):
        pass

    calls = []

    def fake_capture(message, settings):
        calls.append(message)
        raise FakeUnavailable("503")

    monkeypatch.setattr(
        evaluation, "ServiceUnavailableError", FakeUnavailable
    )
    monkeypatch.setattr(
        evaluation, "capture_first_tool_choice", fake_capture
    )
    monkeypatch.setattr(
        evaluation, "sleep", lambda seconds: None
    )

    with pytest.raises(FakeUnavailable):
        evaluation.request_with_retries("Check order", None)

    assert len(calls) == 3


def test_m8_tool_checkpoint_recovers_and_detects_mismatch(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(
        evaluation,
        "REPORT_PATH",
        tmp_path / "after_prompt.json",
    )

    rows = [
        {
            "id": "case-01",
            "status": "scored",
            "passed": True,
        }
    ]

    evaluation.save_checkpoint("known-fingerprint", rows)

    restored = evaluation.load_checkpoint(
        "known-fingerprint", {"case-01"}
    )

    assert restored == rows
    assert not (tmp_path / "after_prompt.json").exists()

    with pytest.raises(ValueError, match="fingerprint"):
        evaluation.load_checkpoint(
            "different-fingerprint", {"case-01"}
        )
