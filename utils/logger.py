"""Logging configuration and setup for WiFi Screen Cast."""

import os
import sys
import logging
from pathlib import Path
from typing import Optional

LOGGER_NAME = "WiFiScreenCast"
DEFAULT_LOG_FORMAT = "%(asctime)s [%(levelname)s] [%(name)s:%(threadName)s] %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

_log_file_path: Optional[Path] = None


def get_log_dir() -> Path:
    """Determine a suitable writable logging directory."""
    # Check if local logs folder in workspace or app directory can be created
    local_dir = Path(__file__).resolve().parent.parent / "logs"
    try:
        local_dir.mkdir(parents=True, exist_ok=True)
        return local_dir
    except (PermissionError, OSError):
        # Fall back to user's AppData on Windows or home directory
        app_data = os.getenv("LOCALAPPDATA") or os.path.expanduser("~")
        fallback_dir = Path(app_data) / "WiFiScreenCast" / "logs"
        fallback_dir.mkdir(parents=True, exist_ok=True)
        return fallback_dir


def setup_logger(level: int = logging.INFO, log_to_file: bool = True) -> logging.Logger:
    """Initialize and configure root logger for the application."""
    global _log_file_path
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(level)

    # Avoid duplicate handlers if setup is called multiple times
    if logger.handlers:
        return logger

    formatter = logging.Formatter(DEFAULT_LOG_FORMAT, datefmt=DATE_FORMAT)

    # Console Handler (stdout)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.setLevel(level)
    logger.addHandler(console_handler)

    if log_to_file:
        try:
            log_dir = get_log_dir()
            _log_file_path = log_dir / "wifi_screen_cast.log"
            file_handler = logging.FileHandler(_log_file_path, encoding="utf-8")
            file_handler.setFormatter(formatter)
            file_handler.setLevel(level)
            logger.addHandler(file_handler)
        except Exception as e:
            logger.warning(f"Could not initialize file logging: {e}")

    logger.propagate = False
    return logger


def get_logger(module_name: Optional[str] = None) -> logging.Logger:
    """Get a named logger child under the application namespace."""
    if not module_name:
        return logging.getLogger(LOGGER_NAME)
    return logging.getLogger(f"{LOGGER_NAME}.{module_name}")


def get_log_file_path() -> Optional[Path]:
    """Return the active log file path."""
    return _log_file_path
