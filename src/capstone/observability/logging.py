import logging


_LOG_FORMAT = (
    "%(asctime)s "
    "%(levelname)s "
    "%(name)s "
    "%(message)s"
)


def configure_logging(
    level: int = logging.INFO,
) -> None:
    """Configure ShopSense application logging."""

    root_logger = logging.getLogger()

    if not root_logger.handlers:
        logging.basicConfig(
            level=level,
            format=_LOG_FORMAT,
        )
    else:
        root_logger.setLevel(level)


def get_logger(name: str) -> logging.Logger:
    """Return a standard application logger."""

    return logging.getLogger(name)
