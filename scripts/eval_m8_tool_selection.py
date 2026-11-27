
"""Evaluate initial LLM tool choices without executing business tools."""

import hashlib
import json
from time import sleep
from unittest.mock import patch

from litellm import ServiceUnavailableError, Timeout

from capstone.agents import action_agent
from capstone.llm.client import generate_tool_message
from capstone.settings import PROJECT_ROOT, Settings


EVAL_DIR = PROJECT_ROOT / "data" / "shopsense" / "eval"
GOLDEN_PATH = EVAL_DIR / "m8_golden_cases.json"
REPORT_PATH = EVAL_DIR / "m8_tool_selection_baseline.json"

SYNTHETIC_ORDER_REF = "M8-EVAL-ORDER-001"
MAX_EVAL_ATTEMPTS = 3

CASE_SPECS = {
    "m8_order_07_lookup_success": (
        "get_order",
        "{owned_existing_order_ref}",
    ),
    "m8_order_08_order_not_found": (
        "get_order",
        "{nonexistent_order_ref}",
    ),
    "m8_order_10_shipment": (
        "get_shipments",
        "{shipped_order_ref}",
    ),
    "m8_route_16_ambiguous": (None, None),
}


def score_tool_selection(
    model_response: dict,
    expected_tool: str | None,
    expected_order_ref: str | None,
) -> dict:
    """Compare the first LLM tool choice with the expected action."""

    calls = model_response.get("tool_calls") or []
    actual_tools = [
        call.get("function", {}).get("name")
        for call in calls
    ]

    if expected_tool is None:
        passed = len(calls) == 0
        return {
            "actual_tools": actual_tools,
            "tool_match": passed,
            "arguments_match": None,
            "passed": passed,
        }

    tool_match = (
        len(calls) == 1
        and actual_tools[0] == expected_tool
    )

    arguments_match = False

    if len(calls) == 1:
        raw_arguments = calls[0].get(
            "function", {}
        ).get("arguments", "")

        try:
            arguments = json.loads(raw_arguments)
        except (TypeError, json.JSONDecodeError):
            arguments = None

        arguments_match = arguments == {
            "order_ref": expected_order_ref
        }

    return {
        "actual_tools": actual_tools,
        "tool_match": tool_match,
        "arguments_match": arguments_match,
        "passed": tool_match and arguments_match,
    }


def capture_first_tool_choice(
    message: str,
    settings: Settings,
) -> dict:
    """Use the real LLM for one decision; simulate every tool."""

    first_response = []
    attempted_tools = []

    def capture_model(*, messages, tools, settings):
        if first_response:
            return {
                "role": "assistant",
                "content": "Evaluation simulation finished.",
            }

        response = generate_tool_message(
            messages=messages,
            tools=tools,
            settings=settings,
        )
        first_response.append(response)
        return response

    def simulated_executor(**kwargs):
        attempted_tools.append(kwargs["name"])
        return {
            "ok": True,
            "data": {"evaluation_only": True},
        }

    with (
        patch.object(
            action_agent,
            "generate_tool_message",
            side_effect=capture_model,
        ),
        patch.object(
            action_agent,
            "execute_tool",
            side_effect=simulated_executor,
        ),
    ):
        action_agent.run_action_agent(
            message=message,
            settings=settings,
        )

    if len(first_response) != 1:
        raise RuntimeError(
            "Exactly one real model decision was expected."
        )

    return {
        "model_response": first_response[0],
        "simulated_tool_attempts": attempted_tools,
    }


def prepare_cases() -> list[dict]:
    dataset = json.loads(
        GOLDEN_PATH.read_text(encoding="utf-8")
    )

    by_id = {
        case["id"]: case
        for case in dataset["cases"]
    }

    if len(by_id) != len(dataset["cases"]):
        raise ValueError("Duplicate golden case IDs.")

    prepared = []

    for case_id, (expected_tool, placeholder) in CASE_SPECS.items():
        if case_id not in by_id:
            raise ValueError(f"Missing golden case: {case_id}")

        message = by_id[case_id]["input"]["message"]

        if placeholder is not None:
            if message.count(placeholder) != 1:
                raise ValueError(
                    f"Expected order placeholder missing: {case_id}"
                )
            message = message.replace(
                placeholder,
                SYNTHETIC_ORDER_REF,
            )

        prepared.append({
            "id": case_id,
            "message": message,
            "expected_tool": expected_tool,
            "expected_order_ref": (
                SYNTHETIC_ORDER_REF
                if expected_tool is not None
                else None
            ),
        })

    return prepared



def checkpoint_path():
    """Derive checkpoint from the selected evaluation report path."""
    return REPORT_PATH.with_name(
        f"{REPORT_PATH.stem}_progress.json"
    )


def evaluation_fingerprint(settings: Settings) -> str:
    """Bind saved results to this golden set, code and model."""
    parts = [
        GOLDEN_PATH.read_bytes(),
        (PROJECT_ROOT / "src/capstone/agents/action_agent.py").read_bytes(),
        (PROJECT_ROOT / "src/capstone/tools/definitions.py").read_bytes(),
        json.dumps(CASE_SPECS, sort_keys=True).encode("utf-8"),
        settings.llm_model.encode("utf-8"),
        str(settings.llm_max_tokens).encode("utf-8"),
        b"m8-tool-selection-evaluation-v2",
    ]
    return hashlib.sha256(b"\x00".join(parts)).hexdigest()


def load_checkpoint(
    fingerprint: str,
    valid_ids: set[str],
) -> list[dict]:
    path = checkpoint_path()
    if not path.exists():
        return []

    data = json.loads(path.read_text(encoding="utf-8"))

    if data.get("fingerprint") != fingerprint:
        raise ValueError(
            "Checkpoint fingerprint differs from current evaluation inputs."
        )

    rows = data.get("results")
    if not isinstance(rows, list):
        raise ValueError("Malformed checkpoint results.")

    ids = []
    for row in rows:
        if (
            not isinstance(row, dict)
            or row.get("status") != "scored"
            or not isinstance(row.get("id"), str)
        ):
            raise ValueError("Invalid checkpoint result.")
        ids.append(row["id"])

    if len(ids) != len(set(ids)) or not set(ids).issubset(valid_ids):
        raise ValueError("Checkpoint contains duplicate or unknown IDs.")

    return rows


def save_checkpoint(fingerprint: str, rows: list[dict]) -> None:
    path = checkpoint_path()
    temporary = path.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(
            {"fingerprint": fingerprint, "results": rows},
            indent=2,
            ensure_ascii=False,
        ) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def request_with_retries(message: str, settings: Settings) -> dict:
    """Retry only transient provider failures, up to a fixed limit."""
    for attempt in range(1, MAX_EVAL_ATTEMPTS + 1):
        try:
            return capture_first_tool_choice(message, settings)
        except (Timeout, ServiceUnavailableError) as error:
            if attempt == MAX_EVAL_ATTEMPTS:
                raise

            delay = 2 ** (attempt - 1)
            print(
                f"Provider unavailable ({type(error).__name__}). "
                f"Retry {attempt}/{MAX_EVAL_ATTEMPTS} in {delay}s."
            )
            sleep(delay)

    raise AssertionError("Unreachable retry state.")


def main() -> None:
    if REPORT_PATH.exists():
        raise SystemExit(
            "Tool-selection baseline exists; refusing to overwrite."
        )

    base_settings = Settings()
    settings = base_settings.model_copy(
        update={
            "llm_timeout_seconds": max(
                base_settings.llm_timeout_seconds,
                60.0,
            )
        }
    )

    prepared = prepare_cases()
    fingerprint = evaluation_fingerprint(settings)
    valid_ids = {case["id"] for case in prepared}

    results = load_checkpoint(fingerprint, valid_ids)
    completed = {row["id"] for row in results}

    if completed:
        print(f"Resuming {len(completed)} completed cases.")

    for case in prepared:
        if case["id"] in completed:
            continue
        try:
            observed = request_with_retries(
                case["message"],
                settings,
            )
        except (Timeout, ServiceUnavailableError) as error:
            raise SystemExit(
                f"Provider unavailable for {case['id']} after "
                f"{MAX_EVAL_ATTEMPTS} attempts. "
                f"Saved {len(results)}/{len(prepared)} results. "
                "Rerun the same command to resume."
            ) from error

        score = score_tool_selection(
            observed["model_response"],
            case["expected_tool"],
            case["expected_order_ref"],
        )

        results.append({
            "id": case["id"],
            "status": "scored",
            "expected_tool": case["expected_tool"],
            "expected_order_ref": case["expected_order_ref"],
            "simulated_tool_attempts": observed[
                "simulated_tool_attempts"
            ],
            **score,
        })
        save_checkpoint(fingerprint, results)
        completed.add(case["id"])

        print(
            f"{case['id']}: "
            f"selected={score['actual_tools']} "
            f"passed={score['passed']}"
        )

    scored = [
        row for row in results
        if row["status"] == "scored"
    ]
    passed = sum(row["passed"] is True for row in scored)

    report = {
        "evaluation": "m8_initial_llm_tool_selection",
        "golden_file": GOLDEN_PATH.name,
        "model": settings.llm_model,
        "cases_requested": len(results),
        "cases_scored": len(scored),
        "cases_passed": passed,
        "provider_timeouts": len(results) - len(scored),
        "all_cases_scored": len(scored) == len(results),
        "pass_rate": (
            passed / len(scored) if scored else None
        ),
        "execution_mode": "real_llm_mocked_tool_executor",
        "limitation": (
            "Evaluates initial tool choice and arguments only. "
            "No real tool execution, refund, or end-to-end result."
        ),
        "results": results,
    }

    REPORT_PATH.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print(
        f"Tool-selection matches: {passed}/{len(scored)} scored "
        f"({len(results) - len(scored)} unavailable)"
    )
    print(f"Report saved: {REPORT_PATH}")


if __name__ == "__main__":
    main()
