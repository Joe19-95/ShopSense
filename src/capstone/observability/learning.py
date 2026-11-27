"""Capture safe workflow summaries when the local learning UI requests them."""

from contextlib import contextmanager
from contextvars import ContextVar
from time import perf_counter
from typing import NotRequired, TypedDict


class LearningStep(TypedDict):
    name: str
    outcome: str
    duration_ms: int
    output: NotRequired[str]
    details: NotRequired[dict]


learning_steps: ContextVar[list[LearningStep] | None] = ContextVar(
    "learning_steps", default=None
)


@contextmanager
def learning_step(name: str):
    steps = learning_steps.get()
    if steps is None:
        yield None
        return

    started = perf_counter()
    step = LearningStep(name=name, outcome="completed", duration_ms=0)
    steps.append(step)
    try:
        yield step
    except BaseException:
        step["outcome"] = "failed"
        raise
    finally:
        step["duration_ms"] = round((perf_counter() - started) * 1000)
