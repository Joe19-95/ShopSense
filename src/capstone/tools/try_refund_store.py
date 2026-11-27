from capstone.observability.logging import (
    configure_logging,
    get_logger,
)
from capstone.tools.refund_store import initialize_refund_store


logger = get_logger(__name__)


configure_logging()

database_path = initialize_refund_store()

logger.info(
    "mock_refund_store_initialized"
)
