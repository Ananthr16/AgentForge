"""Common execution engine utilities."""

import logging
import sys
from pathlib import Path
from typing import Any, Optional

from ...config import config, to_project_relative

logger = logging.getLogger(__name__)


def get_execution_python() -> str:
    """
    Resolve the Python executable for execution (pip, pytest).
    Priority: repo_root/.venv python, backend_root/.venv python, sys.executable.
    Supports both Unix (.venv/bin/python) and Windows (.venv/Scripts/python.exe).
    """
    backend_root = Path(__file__).resolve().parents[3]
    repo_root = backend_root.parent

    # Check both Unix and Windows venv layouts
    candidates = [
        repo_root / ".venv" / "Scripts" / "python.exe",  # Windows
        repo_root / ".venv" / "bin" / "python",           # Unix
        backend_root / ".venv" / "Scripts" / "python.exe",
        backend_root / ".venv" / "bin" / "python",
    ]

    for candidate in candidates:
        if candidate.exists():
            python_path = str(candidate.resolve())
            logger.info("Execution Python resolved to: %s", python_path)
            return python_path

    python_path = sys.executable
    logger.info("Execution Python resolved to: %s", python_path)
    return python_path


def get_execution_dir(run_id: str) -> Path:
    """Get execution directory for a run."""
    return config.RUN_STORAGE_PATH / run_id / "execution"


def get_workspace_path(run_id: str) -> Path:
    """Get workspace path for a run."""
    return get_execution_dir(run_id) / "workspace"


def get_iteration_dir(run_id: str, iteration: int) -> Path:
    """Get iteration directory path."""
    return config.RUN_STORAGE_PATH / run_id / "iterations" / f"iteration_{iteration}"


# to_project_relative imported from config for use by execution_service, etc.
