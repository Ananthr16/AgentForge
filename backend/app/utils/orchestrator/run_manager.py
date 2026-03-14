"""Run status and stage management."""

from pathlib import Path
from typing import Optional

from sqlalchemy.orm import Session

from ...config import config
from ...models.run import Run
from ...utils.memory_engine.run_memory_manager import load_run_memory, save_run_memory


def _run_path(run_id: str) -> Path:
    return config.RUN_STORAGE_PATH / run_id


def get_run(db: Session, run_id: str) -> Optional[Run]:
    """Get Run record by id."""
    return db.get(Run, run_id)


def update_run_status(db: Session, run_id: str, status: str) -> bool:
    """Update Run.status in DB."""
    run = db.get(Run, run_id)
    if not run:
        return False
    run.status = status
    db.commit()
    return True


def update_run_iteration(db: Session, run_id: str, iteration: int) -> bool:
    """Update Run.current_iteration in DB."""
    run = db.get(Run, run_id)
    if not run:
        return False
    run.current_iteration = iteration
    db.commit()
    return True


def sync_run_memory_stage(run_id: str, status: str) -> bool:
    """Update run_memory status if present (optional; run_memory may not have status field)."""
    run_path = _run_path(run_id)
    memory = load_run_memory(run_path)
    if not memory:
        return False
    memory["status"] = status
    return save_run_memory(run_path, memory)
