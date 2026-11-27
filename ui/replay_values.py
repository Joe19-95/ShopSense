"""Capture selected synthetic fixture values for the Learning Lab."""
import sys
from dataclasses import asdict, is_dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest


# Each group describes fields in the test frame, in the order shown in the lab.
PLAN = {
    "tool": [("Shipment lookup fixture", "shipments"), ("Tool result", "result")],
    "invalid": [("Argument validation result", "result")],
    "loop": [("First model tool request", "responses.0"), ("Iteration limit result", "result")],
    "session": [("Messages sent with the follow-up", "model_inputs.1.1:")],
    "trim": [("History returned by SessionMemory", "session.history()")],
    "event": [("Stored case", "case_id"), ("Owner lookup", "owner_result"), ("Other customer lookup", "other_result")],
    "preference": [("Prompts for the owner and another customer", "system_messages")],
    "procedure": [("Original procedure", "original"), ("Reloaded procedure", "updated")],
    "index": [("Chunks sent to the index", "chunks"), ("Qdrant match payload", "matches.0.payload")],
    "hybrid": [("Retrieval question", "question"), ("Candidates supplied to reranker", "rerank.inputs"), ("Ranked passages", "result")],
    "rerank": [("Candidate passages", "passages"), ("Model attempts observed", "generate.call_count"), ("Corrected ranking", "result")],
    "cite": [("Question and ranked evidence", "payload"), ("Raw model response", "model_response"), ("Answer with resolved citation", "result")],
    "abstain": [("Available evidence", "passage"), ("Raw model response", "model_response"), ("Abstention", "result")],
    "partial": [("Expected and retrieved clauses", "matrix", "replacement", "unrelated"), ("Ranking scores", "result")],
    "auto": [("Graph input", "graph_input"), ("Completed graph state", "@states.0"), ("Recorded refund", "result.refund_result", "rows")],
    "approve": [("Graph input", "graph_input"), ("Assessment and approval interrupt", "@states.0"), ("Reviewer decision", "review_decision"), ("Resumed graph state", "@states.1"), ("Recorded refund", "result.refund_result", "rows")],
    "reject": [("Graph input", "graph_input"), ("Assessment and approval interrupt", "@states.0"), ("Reviewer decision", "review_decision"), ("Final graph state", "result.approval_decision", "refund_db_path.exists()")],
    "retry": [("Graph input", "graph_input"), ("Initial approval interrupt", "@states.0"), ("Invalid decision", "review_decision"), ("Retry interrupt", "@states.1"), ("Final retry outcome", "result.invalid_approval_attempts", "result.approval_error", "refund_db_path.exists()")],
    "angry": [("Graph input", "graph_input"), ("Triage, assessment and approval state", "@states.0"), ("Approval payload", "pending.value")],
    "restart": [("Persisted checkpoint", "db_path.exists()", "ready_path.exists()"), ("Stopped process exit code", "paused_process.returncode"), ("Fresh process output", "resumed.stdout", "resumed.returncode")],
    "review": [("Citation counts provided by fixture", "citation_counts"), ("Policy questions sent", "questions"), ("Human approval payload", "pending.value", "result.policy_retry_count")],
    "ship": [("Stub business data", "orders", "shipments"), ("Owner lookups", "found", "pending"), ("Denied and missing lookups", "denied", "missing")],
    "resource": [("Policy resource returned by MCP", "policy"), ("Approval payload", "pending.value")],
    "mcpapprove": [("Resume decision", "decision"), ("Checkpoint exists", "checkpoint.exists()"), ("Persisted refund rows", "rows")],
    "mcpreject": [("Resume decision", "decision"), ("Checkpoint exists", "checkpoint.exists()"), ("Refund database exists", "refund_path.exists()")],
}

STATE_FIELDS = (
    "triage_status", "sentiment", "customer_resolution_preference", "assessment", "next_step",
    "__interrupt__", "approval_decision", "invalid_approval_attempts", "approval_error", "refund_result",
)


def json_value(value):
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    if isinstance(value, (date, Decimal)):
        return str(value)
    if is_dataclass(value):
        return json_value(asdict(value))
    if isinstance(value, dict):
        return {str(key): json_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_value(item) for item in value]
    raise TypeError(f"Unsupported fixture value: {type(value).__name__}")


def pick(scope, selector):
    name, *parts = selector.split(".")
    value = scope[name]
    for part in parts:
        if part == "exists()" and isinstance(value, Path):
            value = value.exists()
        elif part == "history()":
            value = value.history()
        elif part == "inputs":
            value = value.call_args.args[1]
        elif part == "1:":
            value = value[1:]
        elif part.isdecimal():
            value = value[int(part)]
        elif isinstance(value, dict):
            value = value[part]
        else:
            value = getattr(value, part)
    return json_value(value)


class ReplayValues:
    def __init__(self, examples):
        self.examples = examples
        self.values = {}

    @pytest.hookimpl(wrapper=True)
    def pytest_runtest_call(self, item):
        matching = {
            key: PLAN[key] for key, example in self.examples.items()
            if item.nodeid == example["test"] or item.nodeid.startswith(example["test"] + "[")
        }
        if not matching:
            return (yield)
        code = item.obj.__code__
        states = []
        scope = {}
        prior_result = None

        def trace_frame(frame, event, _arg):
            nonlocal prior_result
            current = frame.f_locals.get("result")
            if isinstance(current, dict) and "assessment" in current and current is not prior_result:
                states.append(json_value({key: current[key] for key in STATE_FIELDS if key in current}))
                prior_result = current
            if event == "return":
                scope.update(frame.f_locals)
            return trace_frame

        def trace_call(frame, event, _arg):
            nested_shipping_run = (
                "ship" in matching
                and frame.f_code.co_filename == code.co_filename
                and frame.f_code.co_qualname == code.co_qualname + ".<locals>.run"
            )
            if event == "call" and (frame.f_code is code or nested_shipping_run):
                return trace_frame
            return None

        previous = sys.gettrace()
        sys.settrace(trace_call)
        try:
            outcome = yield
        finally:
            sys.settrace(previous)
        for key, plan in matching.items():
            steps = []
            for title, *selectors in plan:
                values = {
                    selector: pick({**scope, "@states": states}, selector)
                    for selector in selectors
                }
                steps.append({"title": title, "value": next(iter(values.values())) if len(values) == 1 else values})
            self.values.setdefault(key, []).append({"name": item.nodeid.split("::")[-1], "cards": steps})
        return outcome
