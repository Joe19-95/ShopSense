import asyncio
from time import sleep
from collections.abc import Awaitable, Callable
from typing import TypeVar

from capstone.observability.logging import get_logger


T = TypeVar("T")


logger = get_logger(__name__)


TRANSIENT_ERRORS = (
    TimeoutError,
    ConnectionError,
)


async def retry_transient(
    operation: Callable[[], Awaitable[T]],
    *,
    max_attempts: int = 3,
    base_delay_seconds: float = 0.25,
) -> T:
    """Retry only transient technical failures."""

    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1.")

    for attempt in range(1, max_attempts + 1):
        try:
            return await operation()

        except TRANSIENT_ERRORS as error:
            if attempt == max_attempts:
                logger.error(
                    "transient_call_failed attempts=%s error=%s",
                    attempt,
                    type(error).__name__,
                )
                raise

            delay = (
                base_delay_seconds
                * (2 ** (attempt - 1))
            )

            logger.warning(
                "transient_call_retry "
                "attempt=%s "
                "retry_in_seconds=%s "
                "error=%s",
                attempt,
                delay,
                type(error).__name__,
            )

            await asyncio.sleep(delay)

    raise RuntimeError("Retry loop ended unexpectedly.")



def retry_transient_sync(
    operation: Callable[[], T],
    *,
    transient_errors: tuple[type[Exception], ...],
    max_attempts: int = 3,
    base_delay_seconds: float = 1.0,
) -> T:
    """Retry synchronous dependency calls on transient failures only."""

    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1.")

    for attempt in range(1, max_attempts + 1):
        try:
            return operation()

        except transient_errors as error:
            if attempt == max_attempts:
                logger.error(
                    "sync_call_failed attempts=%s error=%s",
                    attempt,
                    type(error).__name__,
                )
                raise

            delay = base_delay_seconds * (2 ** (attempt - 1))

            logger.warning(
                "sync_call_retry attempt=%s delay=%s error=%s",
                attempt,
                delay,
                type(error).__name__,
            )

            sleep(delay)

    raise RuntimeError("Retry loop ended unexpectedly.")
