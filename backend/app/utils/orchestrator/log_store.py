"""Orchestration log storage."""

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from ...utils.memory_engine.common import load_json, save_json
from .common import get_orchestration_dir


def _log_path(run_id: str) -> Path:
    return get_orchestration_dir(run_id) / "orchestration_log.json"


def load_orchestration_log(run_id: str) -> List[Dict[str, Any]]:
    """Load orchestration log entries."""
    path = _log_path(run_id)
    data = load_json(path)
    if data is None:
        return []
    entries = data.get("entries") if isinstance(data, dict) else data
    return list(entries) if isinstance(entries, list) else []


def append_log_entry(
    run_id: str,
    stage: str,
    iteration: Optional[int],
    status: str,
    message: str = "",
    error: Optional[str] = None,
) -> None:
    """Append a log entry and persist."""
    now = datetime.utcnow().isoformat() + "Z"
    entry = {
        "stage": stage,
        "iteration": iteration,
        "status": status,
        "started_at": now,
        "ended_at": now,
        "message": message or "",
    }
    if error:
        entry["error"] = error

    entries = load_orchestration_log(run_id)
    entries.append(entry)

    path = _log_path(run_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    save_json(path, {"entries": entries})


def log_stage_start(run_id: str, stage: str, iteration: Optional[int]) -> str:
    """Log stage start, return started_at timestamp."""
    now = datetime.utcnow().isoformat() + "Z"
    entry = {
        "stage": stage,
        "iteration": iteration,
        "status": "started",
        "started_at": now,
        "ended_at": "",
        "message": "",
    }
    entries = load_orchestration_log(run_id)
    entries.append(entry)
    path = _log_path(run_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    save_json(path, {"entries": entries})
    return now


def log_stage_end(
    run_id: str,
    stage: str,
    iteration: Optional[int],
    status: str,
    message: str = "",
    error: Optional[str] = None,
) -> None:
    """Update the last log entry with end result."""
    entries = load_orchestration_log(run_id)
    if not entries:
        return
    last = entries[-1]
    if last.get("stage") == stage and last.get("status") == "started":
        last["status"] = status
        last["ended_at"] = datetime.utcnow().isoformat() + "Z"
        last["message"] = message or ""
        if error:
            last["error"] = error
        path = _log_path(run_id)
        save_json(path, {"entries": entries})
