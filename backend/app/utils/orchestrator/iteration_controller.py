"""Iteration loop control - check refinement decision, create next iteration."""

from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from sqlalchemy.orm import Session

from ...config import config
from ...utils.memory_engine.common import load_json
from ...utils.memory_engine.run_memory_manager import load_run_memory
from ...services.memory_service import create_iteration


def _run_path(run_id: str) -> Path:
    return config.RUN_STORAGE_PATH / run_id


def get_refinement_decision(run_id: str, iteration: int) -> Optional[Dict[str, Any]]:
    """Load refinement_decision from iteration memory or artifacts."""
    run_path = _run_path(run_id)
    # Try iteration memory first
    from ...utils.memory_engine.iteration_memory_manager import load_iteration_memory
    iter_memory = load_iteration_memory(run_path, iteration)
    if iter_memory:
        rd = iter_memory.get("refinement_decision")
        if rd and isinstance(rd, dict):
            return rd
    # Fall back to artifact
    artifact_path = run_path / "artifacts" / "refinement_decision.json"
    return load_json(artifact_path)


def should_continue_iterating(
    run_id: str,
    current_iteration: int,
    max_iterations: int,
) -> Tuple[bool, Optional[str]]:
    """
    Check if we should create next iteration and loop.
    Returns (should_loop, error_message).
    """
    if current_iteration >= max_iterations:
        return False, None

    rd = get_refinement_decision(run_id, current_iteration)
    if rd is None:
        return False, None  # Conservative: stop if missing

    iteration_required = rd.get("iteration_required")
    if iteration_required is True:
        return True, None
    if iteration_required is False:
        return False, None
    # Malformed or unexpected type: stop conservatively
    return False, None


def create_next_iteration(run_id: str, db: Session) -> Optional[Dict[str, Any]]:
    """Create next iteration. Returns result dict or error dict."""
    result = create_iteration(run_id, db)
    if result is None:
        return {"error": "iteration_failed", "detail": "Could not create iteration"}
    if "error" in result:
        return result
    return result
