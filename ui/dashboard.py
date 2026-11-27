"""UI-only instrumentation for LiteLLM completion calls."""
from functools import wraps


def measure_completion(completion, counts):
    @wraps(completion)
    def counted(*args, **kwargs):
        counter = counts.get()
        if counter is not None:
            counter[0] += 1
        return completion(*args, **kwargs)
    return counted
