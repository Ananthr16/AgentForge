"""Unified memory service - run and iteration management."""

import logging
import os
import secrets
from pathlib import Path
from typing import Any, Optional

from sqlalchemy.orm import Session

from ..config import config, to_project_relative
from ..models.repository import Repository
from ..models.run import Run
from ..utils.memory_engine.artifact_store import load_repo_artifacts, load_repo_metadata
from ..utils.memory_engine.iteration_memory_manager import (
    create_iteration_memory_skeleton,
    load_iteration_memory,
    save_iteration_memory,
)
from ..utils.memory_engine.run_memory_manager import (
    create_run_memory_skeleton,
    load_run_memory,
    save_run_memory,
)

logger = logging.getLogger(__name__)


def _generate_run_id() -> str:
    """Generate unique run_id."""
    return f"run_{secrets.token_hex(4)}"


def _get_repo_by_id(db: Session, repo_id: str) -> Optional[Repository]:
    """Fetch repository by id."""
    return db.get(Repository, repo_id)


def _get_run_by_id(db: Session, run_id: str) -> Optional[Run]:
    """Fetch run by id."""
    return db.get(Run, run_id)


def _run_path(run_id: str) -> Path:
    """Get run directory path."""
    return config.RUN_STORAGE_PATH / run_id


def _repo_path(repo_id: str) -> Path:
    """Get repo directory path."""
    return config.REPO_STORAGE_PATH / repo_id


def _repo_artifacts_path(repo_id: str) -> Path:
    """Get repo artifacts path."""
    return config.REPO_STORAGE_PATH / repo_id / "artifacts"


def init_run(repo_id: str, db: Session) -> Optional[dict]:
    """
    Initialize a new run for a repo.
    Creates run directory, run_memory.json, iteration_1.
    Returns response dict or None if repo not found.
    """
    repo = _get_repo_by_id(db, repo_id)
    if not repo:
        return None

    run_id = _generate_run_id()
    run_path = _run_path(run_id)

    os.makedirs(run_path, exist_ok=True)
    os.makedirs(run_path / "artifacts", exist_ok=True)
    os.makedirs(run_path / "final", exist_ok=True)

    iteration_1_path = run_path / "iterations" / "iteration_1"
    os.makedirs(iteration_1_path, exist_ok=True)

    run_memory = create_run_memory_skeleton(run_id, repo_id, run_path)
    if not save_run_memory(run_path, run_memory):
        return {"error": "save_failed", "detail": "run_memory.json"}

    iter_memory = create_iteration_memory_skeleton(run_id, 1, iteration_1_path)
    if not save_iteration_memory(run_path, 1, iter_memory):
        return {"error": "save_failed", "detail": "iteration_memory.json"}

    run_record = Run(
        id=run_id,
        repo_id=repo_id,
        status="initialized",
        current_iteration=1,
        run_path=str(run_path),
    )
    db.add(run_record)
    db.commit()

    return {
        "run_id": run_id,
        "repo_id": repo_id,
        "status": "initialized",
        "run_memory_path": to_project_relative(run_path / "run_memory.json"),
    }


def get_run_memory(run_id: str, db: Session) -> Optional[dict]:
    """Get full run memory and iteration summaries."""
    run = _get_run_by_id(db, run_id)
    if not run:
        return None

    run_path = _run_path(run_id)
    if not run_path.exists():
        return None

    memory = load_run_memory(run_path)
    if not memory:
        return None

    return memory


def create_iteration(run_id: str, db: Session) -> Optional[dict]:
    """Create next iteration folder and iteration_memory.json."""
    run = _get_run_by_id(db, run_id)
    if not run:
        return None

    run_path = _run_path(run_id)
    if not run_path.exists():
        return None

    memory = load_run_memory(run_path)
    if not memory:
        return None

    current = memory.get("current_iteration", 1)
    next_iter = current + 1

    iter_path = run_path / "iterations" / f"iteration_{next_iter}"
    os.makedirs(iter_path, exist_ok=True)

    iter_memory = create_iteration_memory_skeleton(run_id, next_iter, iter_path)
    if not save_iteration_memory(run_path, next_iter, iter_memory):
        return {"error": "save_failed", "detail": "iteration_memory.json"}

    memory["current_iteration"] = next_iter
    memory["iterations"].append({
        "iteration": next_iter,
        "path": to_project_relative(iter_path / "iteration_memory.json"),
    })
    save_run_memory(run_path, memory)

    run.current_iteration = next_iter
    db.commit()

    return {
        "run_id": run_id,
        "iteration": next_iter,
        "status": "iteration_created",
    }


def load_repo_artifacts_into_memory(run_id: str, db: Session) -> Optional[dict]:
    """
    Load repo artifacts from backend/data/repos/<repo_id>/artifacts/
    into run_memory.json global_context.
    """
    run = _get_run_by_id(db, run_id)
    if not run:
        return None

    run_path = _run_path(run_id)
    if not run_path.exists():
        return None

    memory = load_run_memory(run_path)
    if not memory:
        return None

    repo_id = memory.get("repo_id")
    if not repo_id:
        return {"error": "no_repo", "detail": "Run has no repo_id"}

    repo_artifacts_path = _repo_artifacts_path(repo_id)
    if not repo_artifacts_path.exists():
        return {"error": "artifacts_missing", "detail": "Repo artifacts directory not found"}

    loaded = load_repo_artifacts(repo_artifacts_path)
    if not loaded:
        return {"error": "artifacts_empty", "detail": "No artifacts found to load"}

    gc = memory.get("global_context") or {}
    for key, data in loaded.items():
        gc[key] = data

    repo_path = _repo_path(repo_id)
    repo_metadata = load_repo_metadata(repo_path)
    if repo_metadata:
        gc["repo_metadata"] = repo_metadata

    memory["global_context"] = gc
    if not save_run_memory(run_path, memory):
        return {"error": "save_failed", "detail": "run_memory.json"}

    return {
        "run_id": run_id,
        "status": "repo_artifacts_loaded",
        "loaded_artifacts": sorted(loaded.keys()),
    }


def get_iteration_memory(run_id: str, iteration: int, db: Session) -> Optional[dict]:
    """Get iteration memory for a specific iteration."""
    run = _get_run_by_id(db, run_id)
    if not run:
        return None

    run_path = _run_path(run_id)
    if not run_path.exists():
        return None

    return load_iteration_memory(run_path, iteration)
