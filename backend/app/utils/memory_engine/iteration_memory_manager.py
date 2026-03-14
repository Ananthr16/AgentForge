"""Iteration memory creation and management."""

from datetime import datetime
from pathlib import Path
from typing import Optional

from .common import load_json, save_json


def create_iteration_memory_skeleton(
    run_id: str,
    iteration: int,
    iteration_path: Path,
) -> dict:
    """Create initial iteration_memory structure."""
    return {
        "run_id": run_id,
        "iteration": iteration,
        "status": "initialized",
        "created_at": datetime.utcnow().isoformat() + "Z",
        "strategy_summary": None,
        "generated_tests": [],
        "execution_results": None,
        "failure_analysis": None,
        "coverage_gaps": [],
        "refinement_decision": None,
    }


def load_iteration_memory(run_path: Path, iteration: int) -> Optional[dict]:
    """Load iteration_memory.json for given iteration."""
    path = run_path / "iterations" / f"iteration_{iteration}" / "iteration_memory.json"
    return load_json(path)


def save_iteration_memory(run_path: Path, iteration: int, data: dict) -> bool:
    """Save iteration_memory.json for given iteration."""
    path = run_path / "iterations" / f"iteration_{iteration}" / "iteration_memory.json"
    return save_json(path, data)
