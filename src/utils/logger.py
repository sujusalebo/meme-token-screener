"""
Structured Logging Setup
"""

import logging
import sys
from pathlib import Path


def setup_logging(config: dict = None):
    """Set up structured logging."""
    config = config or {}

    level = getattr(logging, config.get("level", "INFO").upper(), logging.INFO)
    log_file = config.get("file", "./data/screener.log")

    # Create log directory
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)

    # Configure root logger
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(log_file),
        ],
    )

    # Suppress noisy libraries
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("web3").setLevel(logging.WARNING)
