"""Logging configuration for the application."""

import logging
import os
import sys
from pathlib import Path


def setup_logging(log_dir: Path) -> None:
    """
    Configure logging to console and file.

    - Logs to console (stdout)
    - Logs to {log_dir}/app.log (backend/logs/app.log)
    - Includes timestamps and log level
    """
    os.makedirs(log_dir, exist_ok=True)
    log_file = log_dir / "app.log"

    log_format = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"

    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    # Clear existing handlers
    root_logger.handlers.clear()

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(logging.Formatter(log_format, datefmt=date_format))
    root_logger.addHandler(console_handler)

    # File handler
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(logging.Formatter(log_format, datefmt=date_format))
    root_logger.addHandler(file_handler)
