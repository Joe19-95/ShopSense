from contextlib import contextmanager
from langfuse import get_client


@contextmanager
def trace_dependency(name: str, **metadata):
    details = {
        "attempts": 0,
        "retry_count": 0,
        "used_fallback": False,
        **metadata,
    }

    failure = None
    client = get_client()

    with client.start_as_current_observation(
        name=name,
        as_type="span",
    ) as observation:
        try:
            yield details
            details.setdefault("outcome", "success")

        except Exception as error:
            failure = error
            details["outcome"] = "error"
            details["error_type"] = type(error).__name__

        finally:
            observation.update(
                metadata=details,
                level="ERROR" if failure else "DEFAULT",
            )

    # Preserve the original exception for application handling.
    # Raise outside the span to avoid recording raw error details.
    if failure is not None:
        raise failure



def record_fallback(reason: str, *, boundary: str) -> None:
    with trace_dependency(
        "reliability.fallback",
        boundary=boundary,
        fallback_reason=reason,
    ) as details:
        details["used_fallback"] = True
        details["outcome"] = "fallback"
