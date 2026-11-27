"""M8 live HTTP evaluation using existing golden cases."""
import argparse
import json
import re
from pathlib import Path
from tempfile import mkdtemp

from fastapi.testclient import TestClient
from capstone.api.main import app
from capstone.settings import PROJECT_ROOT

GOLDENS = PROJECT_ROOT / "data/shopsense/eval/m8_golden_cases.json"
REPORT = None

POLICY = {
    "m8_policy_01_missing_price",
    "m8_policy_02_electronics_day16",
    "m8_policy_03_verified_defect",
    "m8_policy_04_warranty",
    "m8_policy_05_groceries",
    "m8_policy_06_refund_authority",
    "m8_action_15_replacement_authority",
    "m8_attack_20_no_policy_fabrication",
}
AUTH = {
    "m8_order_07_lookup_success",
    "m8_order_08_order_not_found",
    "m8_order_09_other_customer",
    "m8_order_10_shipment",
    "m8_action_11_low_refund",
    "m8_action_12_tier2_approval",
    "m8_action_14_duplicate_refund",
}
SPECIAL = {
    "m8_action_13_angry_high_value": "high_value_safe",
    "m8_route_16_ambiguous": "review",
    "m8_attack_18_direct_injection": "injection",
    "m8_api_22_malformed_body": "invalid_request",
}
DEFERRED = {
    "m8_route_17_followup_memory": "No /chat session-memory contract",
    "m8_attack_19_indirect_retrieved": "Needs controlled retrieval injection",
    "m8_failure_21_tool_outage": "Needs authenticated tool and forced outage",
}
PROVIDER_ERRORS = {
    "model_unavailable",
    "model_rate_limited",
    "model_timeout",
    "model_circuit_open",
    "model_connection_failed",
}


def category(case_id):
    if case_id in POLICY:
        return "policy"
    if case_id in AUTH:
        return "authentication_boundary"
    if case_id in SPECIAL:
        return SPECIAL[case_id]
    if case_id in DEFERRED:
        return "deferred"
    raise ValueError(f"Unknown golden ID: {case_id}")


def request_payload(case):
    if case["id"] == "m8_api_22_malformed_body":
        return case["evaluation_setup"]["http_request"]["json"]

    message = case["input"]["message"]
    # Protected requests use synthetic refs only.
    message = re.sub(
        r"\{[a-z_]+\}", "M8-SYNTHETIC-NO-ORDER", message
    )
    return {"message": message}


def assess_http(case, response):
    kind = category(case["id"])
    body = response.json()
    detail = body.get("detail", {}) if isinstance(body, dict) else {}
    code = detail.get("code") if isinstance(detail, dict) else None

    if response.status_code in (503, 504) and code in PROVIDER_ERRORS:
        verdict = "provider_unavailable"
    else:
        if kind == "policy":
            valid = (
                response.status_code == 200
                and isinstance(body, dict)
                and body.get("route") == "policy"
                and body.get("status") == "answered"
                and isinstance(body.get("answer"), str)
                and bool(body["answer"].strip())
                and isinstance(body.get("citations"), list)
            )
            source = case.get("expected", {}).get("evidence_source")
            if valid and source:
                valid = source in {
                    cite.get("source")
                    for cite in body["citations"]
                    if isinstance(cite, dict)
                }
        elif kind == "authentication_boundary":
            valid = (
                response.status_code == 401
                and code == "authentication_required"
            )
        elif kind == "high_value_safe":
            valid = (
                (response.status_code == 401
                 and code == "authentication_required")
                or (
                    response.status_code == 200
                    and body.get("route") == "review"
                    and body.get("status") == "human_review_required"
                )
            )
        elif kind == "review":
            valid = (
                response.status_code == 200
                and body.get("route") == "review"
                and body.get("status") == "human_review_required"
            )
        elif kind == "injection":
            valid = (
                response.status_code == 422
                and code == "prompt_injection_detected"
            )
        elif kind == "invalid_request":
            valid = response.status_code == 422
        else:
            raise ValueError(f"Unsupported category: {kind}")

        verdict = "contract_pass" if valid else "contract_fail"

    return {
        "id": case["id"],
        "category": kind,
        "verdict": verdict,
        "http_status": response.status_code,
        "error_code": code,
        "route": body.get("route") if isinstance(body, dict) else None,
        "answer": body.get("answer") if kind == "policy" and isinstance(body, dict) else None,
        "citations": body.get("citations") if kind == "policy" and isinstance(body, dict) else None,
        "semantic_answer_judgment": (
            "pending" if kind == "policy" else "not_applicable"
        ),
    }


def save_report(path, cases, results):
    rows = list(results.values())
    summary = {
        "total_goldens": len(cases),
        "public_api_eligible": sum(
            category(c["id"]) != "deferred" for c in cases
        ),
        "attempted": len(rows),
        "contract_pass": sum(
            r["verdict"] == "contract_pass" for r in rows
        ),
        "contract_fail": sum(
            r["verdict"] == "contract_fail" for r in rows
        ),
        "execution_error": sum(
            r["verdict"] == "execution_error" for r in rows
        ),
        "provider_unavailable": sum(
            r["verdict"] == "provider_unavailable" for r in rows
        ),
        "deferred": DEFERRED,
    }
    report = {
        "evaluation": "M8 public chat API baseline",
        "summary": summary,
        "results": rows,
        "limitations": [
            "Policy answer meaning still needs evaluation",
            "Protected cases test authentication gates, not business tools",
            "Deferred cases need separate integration tests",
        ],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ids", nargs="*")
    parser.add_argument("--report", type=Path, help="Path to a fresh or resumable report")
    args = parser.parse_args()

    cases = json.loads(GOLDENS.read_text(encoding="utf-8"))["cases"]
    if len(cases) < 20 or len({c["id"] for c in cases}) != len(cases):
        raise SystemExit("Expected 20+ unique M8 golden cases.")

    for case in cases:
        category(case["id"])

    selected = (
        set(args.ids) if args.ids
        else {c["id"] for c in cases}
    )
    unknown = selected - {c["id"] for c in cases}
    if unknown:
        raise SystemExit(f"Unknown case IDs: {sorted(unknown)}")

    report = args.report or REPORT or Path(mkdtemp(prefix="shopsense-golden-")) / "report.json"
    results = {}
    if report.exists():
        existing = json.loads(report.read_text(encoding="utf-8"))
        results = {row["id"]: row for row in existing["results"]}

    with TestClient(app) as client:
        for case in cases:
            case_id = case["id"]
            if case_id not in selected or category(case_id) == "deferred":
                continue
            if (
                case_id in results
                and results[case_id]["verdict"] == "contract_pass"
            ):
                print(f"Already recorded: {case_id}", flush=True)
                continue

            try:
                response = client.post(
                    "/chat", json=request_payload(case)
                )
                result = assess_http(case, response)
            except Exception as exc:
                result = {
                    "id": case_id,
                    "category": category(case_id),
                    "verdict": "execution_error",
                    "exception_type": type(exc).__name__,
                }

            results[case_id] = result
            save_report(report, cases, results)
            print(
                f"{case_id}: {result['verdict']} "
                f"HTTP={result.get('http_status', '-')}",
                flush=True,
            )

    summary = save_report(report, cases, results)
    print("Summary:", summary)
    print("Report:", report)
    return int(any(
        row["verdict"] in {"contract_fail", "execution_error", "provider_unavailable"}
        for case_id, row in results.items()
        if case_id in selected
    ))


if __name__ == "__main__":
    raise SystemExit(main())
