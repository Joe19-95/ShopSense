import logging

from capstone.observability.logging import get_logger


def test_m7_logger_supports_leveled_diagnostics(
    caplog,
):
    logger = get_logger(
        "capstone.tests.m7"
    )

    with caplog.at_level(logging.INFO):
        logger.info(
            "llm_call_completed model=%s total_tokens=%s",
            "test-model",
            2200,
        )

    assert (
        "llm_call_completed "
        "model=test-model "
        "total_tokens=2200"
        in caplog.text
    )
