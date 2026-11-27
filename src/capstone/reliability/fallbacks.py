from capstone.observability.logging import get_logger


logger = get_logger(__name__)


def order_lookup_fallback(
    error: Exception,
) -> dict[str, str | bool]:
    """Return a safe result when the order system is unavailable."""

    logger.warning(
        "order_lookup_fallback used_fallback=true error=%s",
        type(error).__name__,
    )

    return {
        "status": "service_unavailable",
        "used_fallback": True,
        "fallback_reason": "order_system_unavailable",
    }
