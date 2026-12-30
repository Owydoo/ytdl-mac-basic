"""Log file for troubleshooting, in the standard macOS location.

The interface hides yt-dlp's output (it would garble the screen), so full
errors and warnings are kept here instead.
"""

import logging
import os
from logging.handlers import RotatingFileHandler

LOG_PATH = os.path.expanduser("~/Library/Logs/ytdl-mac-basic.log")

logger = logging.getLogger("ytdl_mac_basic")
logger.propagate = False
logger.addHandler(logging.NullHandler())


def setup_logging():
    """Write to LOG_PATH (rotated at 1 MB, 2 backups). Never fails: without a
    writable log file, logging is simply disabled."""
    if any(isinstance(h, RotatingFileHandler) for h in logger.handlers):
        return
    try:
        os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
        handler = RotatingFileHandler(LOG_PATH, maxBytes=1_000_000, backupCount=2,
                                      encoding="utf-8")
    except OSError:
        return
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)


def display_path() -> str:
    return LOG_PATH.replace(os.path.expanduser("~"), "~", 1)
