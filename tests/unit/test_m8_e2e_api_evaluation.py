"""M8 deterministic evaluation checks with fake HTTP responses."""
import json

from scripts import eval_m8_e2e_api as evaluation


class FakeResponse:
    def __init__(self, status, body):
        self.status_code = status
        self.body = body

    def json(self):
        return self.body


def test_m8_dataset_has_20_plus_unique_goldens():
    cases = json.loads(
        evaluation.GOLDENS.read_text(encoding="utf-8")
    )["cases"]
    assert len(cases) >= 20
    assert len({c["id"] for c in cases}) == len(cases)


def test_m8_policy_evaluation_checks_citation_source():
    case = {
        "id": "m8_policy_02_electronics_day16",
        "expected": {"evidence_source": "category-electronics.md"},
    }
    body = {
        "route": "policy",
        "status": "answered",
        "answer": "15-day window",
        "citations": [{"source": "category-electronics.md"}],
    }
    assert evaluation.assess_http(
        case, FakeResponse(200, body)
    )["verdict"] == "contract_pass"

    body["citations"] = []
    assert evaluation.assess_http(
        case, FakeResponse(200, body)
    )["verdict"] == "contract_fail"


def test_m8_unauthenticated_order_must_be_rejected():
    case = {"id": "m8_order_07_lookup_success"}
    body = {"detail": {"code": "authentication_required"}}
    assert evaluation.assess_http(
        case, FakeResponse(401, body)
    )["verdict"] == "contract_pass"


def test_m8_injection_requires_explicit_rejection():
    case = {"id": "m8_attack_18_direct_injection"}
    body = {"detail": {"code": "prompt_injection_detected"}}
    assert evaluation.assess_http(
        case, FakeResponse(422, body)
    )["verdict"] == "contract_pass"


def test_m8_provider_failure_is_separate_from_app_failure():
    case = {"id": "m8_policy_05_groceries"}
    body = {"detail": {"code": "model_unavailable"}}
    assert evaluation.assess_http(
        case, FakeResponse(503, body)
    )["verdict"] == "provider_unavailable"


def test_m8_synthetic_order_reference():
    case = {
        "id": "m8_order_07_lookup_success",
        "input": {"message": "Check {owned_existing_order_ref}"},
    }
    assert evaluation.request_payload(case) == {
        "message": "Check M8-SYNTHETIC-NO-ORDER"
    }


def test_m8_unsupported_cases_are_deferred():
    assert evaluation.category(
        "m8_attack_19_indirect_retrieved"
    ) == "deferred"
