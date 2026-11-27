"""Generate the Learn Mode replays using the original M1 test fixtures and code."""
import ast
import json
import re
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient
from pydantic import ValidationError

from capstone.api.main import app
from capstone.agents.intake_agent import triage_refund_ticket
from capstone.schemas.intake import SupportTicket
from capstone.settings import Settings

ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT / "ui" / "dist" / "evidence.json"
API_TEST = "tests/integration/test_intake_api.py"
AGENT_TEST = "tests/unit/test_intake_agent.py"
URGENCY_CASES = "evaluation/m1_urgency_cases.json"
URGENCY_REPORT = "evaluation/m1_urgency_after_m5_fix.txt"


def urgency_replays(cases):
    path = ROOT / URGENCY_REPORT
    if not path.is_file():
        return {}
    raw = path.read_bytes()
    report = raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig").replace("\r\n", "\n")
    replays = {}
    for case in cases:
        match = re.search(r"^Case: " + re.escape(case["id"]) + r"\s*\n(.*?)(?=^Case: |^Cases attempted:|\Z)", report, re.M | re.S)
        if match is None:
            continue
        output = match.group(1)
        failure = re.search(r"^Classification failed: (\w+)$", output, re.M)
        prediction = re.search(
            r"^Predicted urgency: (\w+)\nExpected urgency: (\w+)\nPredicted sentiment: (\w+)\nMatch: (True|False)$",
            output, re.M,
        )
        if failure:
            result = {"error_type": failure[1]}
        elif prediction and prediction[2] == case["expected_urgency"]:
            result = {
                "predicted_urgency": prediction[1], "expected_urgency": prediction[2],
                "predicted_sentiment": prediction[3], "match": prediction[4] == "True",
            }
        else:
            continue
        replays[case["id"]] = {**case, "result": result, "source": URGENCY_REPORT}
    return replays


def function(path, name):
    tree = ast.parse((ROOT / path).read_text(encoding="utf-8"))
    return next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == name)


def assigned_constant(node, name):
    assignment = next(
        statement for statement in node.body if isinstance(statement, ast.Assign)
        and isinstance(statement.targets[0], ast.Name) and statement.targets[0].id == name
    )
    return ast.literal_eval(assignment.value)


def fixture_message(node):
    return next(
        ast.literal_eval(key.value) for call in ast.walk(node)
        if isinstance(call, ast.Call) for key in call.keywords if key.arg == "json"
    )["message"]


success = function(API_TEST, "test_classify_returns_validated_ticket")
failure = function(API_TEST, "test_invalid_model_json_returns_502")
raw_valid = assigned_constant(success, "model_output")
raw_invalid = next(
    ast.literal_eval(node.value) for node in ast.walk(failure)
    if isinstance(node, ast.keyword) and node.arg == "return_value" and isinstance(node.value, ast.Constant)
)
settings = Settings(_env_file=None, llm_model="test/model", llm_api_key="test-key")


def replay(message, raw, triage=False):
    capture = {}
    route = next(route for route in app.routes if getattr(route, "path", None) == "/api/v1/tickets/classify")
    classify = route.dependant.call
    validate = SupportTicket.model_validate_json

    def capture_request(request):
        capture["validated_request"] = request.model_dump(mode="json")
        return classify(request)

    def capture_ticket(value, *args, **kwargs):
        capture["model_text"] = value
        try:
            ticket = validate(value, *args, **kwargs)
        except ValidationError as error:
            capture["validation_errors"] = error.errors(include_url=False, include_input=False)
            raise
        capture["ticket"] = ticket.model_dump(mode="json")
        return ticket

    provider_response = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=raw))])
    with (
        patch("capstone.api.main.Settings", return_value=settings),
        patch("capstone.llm.client.completion", return_value=provider_response) as completion,
        patch.object(route.dependant, "call", capture_request),
        patch.object(SupportTicket, "model_validate_json", side_effect=capture_ticket),
        TestClient(app) as test,
    ):
        if triage:
            result = triage_refund_ticket(message, "KW-O-000950", settings)
            status = None
        else:
            response = test.post("/api/v1/tickets/classify", json={"message": message})
            result, status = response.json(), response.status_code

        assert completion.call_count == 1
        args = completion.call_args.kwargs
        capture["messages"] = args["messages"]
        if not triage:
            assert capture["validated_request"]["message"] == message
        if triage:
            capture["expected_order_ref"] = "KW-O-000950"
        return {
            "message": message, "result": result, "status": status, "capture": capture,
            "requests": completion.call_count,
            "config": {key: args[key] for key in ("model", "max_tokens", "timeout", "num_retries")},
            "source": API_TEST,
        }


track = replay(fixture_message(success), raw_valid)
invalid = replay(fixture_message(failure), raw_invalid)
triage = replay(fixture_message(success), raw_valid, triage=True)
triage["source"] = "src/capstone/agents/intake_agent.py"
assert track["status"] == 200 and invalid["status"] == 502
assert triage["result"]["triage_status"] == "not_a_refund"

paths = [
    "src/capstone/llm/client.py", "src/capstone/settings.py", "src/capstone/schemas/intake.py",
    "src/capstone/agents/intake_agent.py", "src/capstone/api/main.py",
    "prompts/intake.md", "scripts/evaluate_urgency.py", API_TEST, AGENT_TEST, URGENCY_CASES,
]
sources = {path: (ROOT / path).read_text(encoding="utf-8") for path in paths}
urgency = json.loads(sources[URGENCY_CASES])
DEST.write_text(json.dumps({
    "replays": {"track": track, "invalid": invalid, "triage": triage},
    "urgency": urgency,
    "urgencyReplays": urgency_replays(urgency),
    "sources": sources,
}, ensure_ascii=False), encoding="utf-8")
print("Generated tracking, invalid JSON, and refund triage replays.")
