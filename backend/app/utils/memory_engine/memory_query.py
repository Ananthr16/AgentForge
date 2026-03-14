"""Memory query helpers - reusable by later engines."""

from pathlib import Path
from typing import Any, Optional

from .common import load_json
from .iteration_memory_manager import load_iteration_memory
from .run_memory_manager import load_run_memory


def load_run_memory_by_id(run_storage_path: Path, run_id: str) -> Optional[dict]:
    """Load run memory by run_id."""
    run_path = run_storage_path / run_id
    return load_run_memory(run_path)


def save_run_memory_by_id(
    run_storage_path: Path,
    run_id: str,
    data: dict,
) -> bool:
    """Save run memory by run_id."""
    from .run_memory_manager import save_run_memory

    run_path = run_storage_path / run_id
    return save_run_memory(run_path, data)


def load_iteration_memory_by_id(
    run_storage_path: Path,
    run_id: str,
    iteration: int,
) -> Optional[dict]:
    """Load iteration memory by run_id and iteration."""
    run_path = run_storage_path / run_id
    return load_iteration_memory(run_path, iteration)


def save_iteration_memory_by_id(
    run_storage_path: Path,
    run_id: str,
    iteration: int,
    data: dict,
) -> bool:
    """Save iteration memory by run_id and iteration."""
    from .iteration_memory_manager import save_iteration_memory

    run_path = run_storage_path / run_id
    return save_iteration_memory(run_path, iteration, data)


def get_current_iteration_by_id(run_storage_path: Path, run_id: str) -> int:
    """Get current iteration for run."""
    from .run_memory_manager import get_current_iteration

    run_path = run_storage_path / run_id
    return get_current_iteration(run_path)


def get_repo_context_slice_by_id(
    run_storage_path: Path,
    run_id: str,
) -> Optional[dict]:
    """Get global_context (repo context) from run memory."""
    from .run_memory_manager import get_repo_context_slice

    run_path = run_storage_path / run_id
    return get_repo_context_slice(run_path)
