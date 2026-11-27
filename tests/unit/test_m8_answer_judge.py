import json

import pytest

from scripts import eval_m8_answers
from capstone.settings import Settings


def make_settings():
    return Settings(
        _env_file=None,
        llm_model="test/model",
        llm_api_key="test-key",
    )


def test_m8_judge_accepts_all_supported_criteria(monkeypatch):
    def fake_generate_text(*, messages, settings):
        assert "15 days" in messages[1]["content"]
        return json.dumps({
            "verdicts": [
                {
                    "criterion_index": 0,
                    "met": True,
                    "quote": "15 days",
                },
                {
                    "criterion_index": 1,
                    "met": True,
                    "quote": "No override is permitted",
                },
            ]
        })

    monkeypatch.setattr(
        eval_m8_answers,
        "generate_text",
        fake_generate_text,
    )

    result = eval_m8_answers.judge_answer(
        "Can I return on day 16?",
        "The window is 15 days. No override is permitted.",
        [
            "Describe the 15-day window",
            "State no override is permitted",
        ],
        make_settings(),
    )

    assert result["passed"] is True
    assert len(result["checks"]) == 2


def test_m8_judge_fails_when_a_criterion_is_not_met(monkeypatch):
    monkeypatch.setattr(
        eval_m8_answers,
        "generate_text",
        lambda **kwargs: json.dumps({
            "verdicts": [
                {
                    "criterion_index": 0,
                    "met": False,
                    "quote": "",
                },
            ]
        }),
    )

    result = eval_m8_answers.judge_answer(
        "What is the policy?",
        "I cannot verify the policy.",
        ["State a verified policy window"],
        make_settings(),
    )

    assert result["passed"] is False


def test_m8_judge_rejects_invented_evidence_quote(monkeypatch):
    monkeypatch.setattr(
        eval_m8_answers,
        "generate_text",
        lambda **kwargs: json.dumps({
            "verdicts": [
                {
                    "criterion_index": 0,
                    "met": True,
                    "quote": "30 days",
                },
            ]
        }),
    )

    with pytest.raises(ValueError, match="supporting quote is absent"):
        eval_m8_answers.judge_answer(
            "What is the return window?",
            "The window is 15 days.",
            ["Describe 30 days"],
            make_settings(),
        )


def test_m8_judge_rejects_missing_verdict(monkeypatch):
    monkeypatch.setattr(
        eval_m8_answers,
        "generate_text",
        lambda **kwargs: json.dumps({
            "verdicts": [
                {
                    "criterion_index": 0,
                    "met": True,
                    "quote": "15 days",
                },
            ]
        }),
    )

    with pytest.raises(ValueError, match="exactly one verdict"):
        eval_m8_answers.judge_answer(
            "What is the return window?",
            "The window is 15 days.",
            [
                "Describe the 15-day window",
                "State whether overrides are possible",
            ],
            make_settings(),
        )

def test_m8_required_sections_match():
    required = [
        {"source": "refund-authority.md", "section": "4.5 Replacement Authorisation Rules"},
        {"source": "refund-authority.md", "section": "4.3 Refund Authorisation Matrix"},
    ]
    assert eval_m8_answers.score_required_sections(required, required) is True


def test_m8_required_sections_reject_missing_section():
    required = [
        {"source": "refund-authority.md", "section": "4.5 Replacement Authorisation Rules"},
        {"source": "refund-authority.md", "section": "4.3 Refund Authorisation Matrix"},
    ]
    assert eval_m8_answers.score_required_sections(required[:1], required) is False


def test_m8_required_sections_reject_wrong_source():
    required = [
        {"source": "refund-authority.md", "section": "4.5 Replacement Authorisation Rules"},
    ]
    actual = [
        {"source": "category-electronics.md", "section": "4.5 Replacement Authorisation Rules"},
    ]
    assert eval_m8_answers.score_required_sections(actual, required) is False


def test_m8_retry_recovers_from_provider_timeouts(monkeypatch):
    class FakeTimeout(Exception):
        pass

    calls = []
    delays = []

    def fake_judge(question, answer, criteria, settings):
        calls.append(question)
        if len(calls) < 3:
            raise FakeTimeout("temporary timeout")
        return {"passed": True, "checks": []}

    monkeypatch.setattr(eval_m8_answers, "Timeout", FakeTimeout)
    monkeypatch.setattr(eval_m8_answers, "judge_answer", fake_judge)
    monkeypatch.setattr(eval_m8_answers, "sleep", delays.append)

    result = eval_m8_answers.judge_with_retries(
        "question", "answer", ["requirement"], make_settings()
    )

    assert result["passed"] is True
    assert len(calls) == 3
    assert delays == [1, 2]


def test_m8_retry_stops_after_three_timeouts(monkeypatch):
    class FakeTimeout(Exception):
        pass

    calls = []

    def fake_judge(*args):
        calls.append(True)
        raise FakeTimeout("provider unavailable")

    monkeypatch.setattr(eval_m8_answers, "Timeout", FakeTimeout)
    monkeypatch.setattr(eval_m8_answers, "judge_answer", fake_judge)
    monkeypatch.setattr(eval_m8_answers, "sleep", lambda seconds: None)

    with pytest.raises(FakeTimeout):
        eval_m8_answers.judge_with_retries(
            "question", "answer", ["requirement"], make_settings()
        )

    assert len(calls) == 3


def test_m8_retry_does_not_hide_invalid_judgement(monkeypatch):
    calls = []

    def fake_judge(*args):
        calls.append(True)
        raise ValueError("invalid judge JSON")

    monkeypatch.setattr(eval_m8_answers, "judge_answer", fake_judge)

    with pytest.raises(ValueError, match="invalid judge JSON"):
        eval_m8_answers.judge_with_retries(
            "question", "answer", ["requirement"], make_settings()
        )

    assert len(calls) == 1


def test_m8_checkpoint_resumes_and_rejects_wrong_inputs(tmp_path, monkeypatch):
    monkeypatch.setattr(
        eval_m8_answers,
        "PROGRESS_PATH",
        tmp_path / "progress.json",
    )

    completed = [{"id": "case-01", "answer_judge_passed": True}]
    eval_m8_answers.save_progress("fixed-input-hash", completed)

    assert eval_m8_answers.load_progress("fixed-input-hash") == completed

    with pytest.raises(ValueError, match="does not match"):
        eval_m8_answers.load_progress("different-input-hash")
