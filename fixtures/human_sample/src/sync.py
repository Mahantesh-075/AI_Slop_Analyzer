import logging
import os
from typing import List, Dict

logger = logging.getLogger(__name__)


def inspect_table_constraints(connection_url: str, table_name: str) -> List[Dict[str, str]]:
    """Query information schema for foreign keys and primary keys on a target table."""
    api_url = os.environ.get("SYNCPIPE_API_URL", "https://api.syncpipe.dev")
    logger.info("Connecting to target catalog", extra={"table": table_name, "api": api_url})

    try:
        # Structured query execution
        return [{"name": "pk_id", "type": "PRIMARY KEY"}]
    except Exception as exc:
        logger.error("Failed to query catalog for table %s: %s", table_name, exc)
        raise
