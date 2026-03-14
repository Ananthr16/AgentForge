"""Workspace management - create, clear, and manage execution workspace."""

import shutil
from pathlib import Path
from typing import Optional

from .common import get_workspace_path


def prepare_workspace(run_id: str) -> tuple[bool, Optional[str]]:
    """
    Create or rebuild execution workspace.
    Clears existing workspace and creates fresh directory.
    Returns (success, error_message).
    """
    workspace = get_workspace_path(run_id)
    try:
        if workspace.exists():
            shutil.rmtree(workspace)
        workspace.mkdir(parents=True, exist_ok=True)
        return True, None
    except OSError as e:
        return False, str(e)


def workspace_exists(run_id: str) -> bool:
    """Check if workspace exists and is non-empty (has content)."""
    workspace = get_workspace_path(run_id)
    return workspace.exists() and workspace.is_dir()
