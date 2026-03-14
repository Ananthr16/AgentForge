"""Run memory creation and management."""

from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from ...config import to_project_relative
from .common import load_json, save_json


def create_run_memory_skeleton(
    run_id: str,
    repo_id: str,
    run_path: Path,
) -> dict:
    """Create initial run_memory structure."""
    return {
        "run_id": run_id,
        "repo_id": repo_id,
        "status": "initialized",
        "current_iteration": 1,
        "created_at": datetime.utcnow().isoformat() + "Z",
        "global_context": {
            "repo_metadata": {},
            "repo_structure": None,
            "dependency_summary": None,
            "route_inventory": None,
            "schema_inventory": None,
            "service_inventory": None,
            "model_inventory": None,
            "auth_summary": None,
            "database_summary": None,
            "repo_graph": None,
        },
        "iterations": [
            {
                "iteration": 1,
                "path": to_project_relative(run_path / "iterations" / "iteration_1" / "iteration_memory.json"),
            }
        ],
        "final_outputs": {
            "repair_plan": None,
            "cursor_prompt": None,
        },
    }


def load_run_memory(run_path: Path) -> Optional[dict]:
    """Load run_memory.json from run directory."""
    path = run_path / "run_memory.json"
    return load_json(path)


def save_run_memory(run_path: Path, data: dict) -> bool:
    """Save run_memory.json to run directory."""
    path = run_path / "run_memory.json"
    return save_json(path, data)


def get_current_iteration(run_path: Path) -> int:
    """Get current iteration number from run memory."""
    mem = load_run_memory(run_path)
    if not mem:
        return 0
    return mem.get("current_iteration", 0)


def get_repo_context_slice(run_path: Path) -> Optional[dict]:
    """Get global_context from run memory."""
    mem = load_run_memory(run_path)
    if not mem:
        return None
    return mem.get("global_context")
