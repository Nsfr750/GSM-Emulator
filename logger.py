"""
Logging system for the GSM / LTE Smart Card Emulator.

Writes timestamped log records both to the console and to a rotating
log file under the ``logs/`` directory.

Usage:
    from logger import get_logger
    log = get_logger("my_module")
    log.info("message")

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

import logging
import os
from logging.handlers import RotatingFileHandler
from typing import Optional

LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
LOG_FILE = os.path.join(LOG_DIR, "gsm_emulator.log")

_DEFAULT_FORMAT = "%(asctime)s [%(levelname)-8s] %(name)s: %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def get_logger(
    name: str = "gsm_emulator", level: int = logging.INFO, log_file: Optional[str] = LOG_FILE
) -> logging.Logger:
    """Return a configured logger writing to console and a rotating file.

    Args:
        name: logger name (usually the calling module)
        level: minimum logging level
        log_file: destination file (None disables file logging)

    Returns:
        Configured ``logging.Logger`` instance.
    """
    logger = logging.getLogger(name)

    # Avoid attaching duplicate handlers on repeated calls
    if logger.handlers:
        return logger

    logger.setLevel(level)
    formatter = logging.Formatter(_DEFAULT_FORMAT, datefmt=_DATE_FORMAT)

    console = logging.StreamHandler()
    console.setFormatter(formatter)
    logger.addHandler(console)

    if log_file:
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        file_handler = RotatingFileHandler(
            log_file, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger
