"""Orchestration service - coordinate full pipeline execution."""

import logging
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from ..utils.orchestrator.common import ALL_STAGES, validate_run_id
from ..utils.orchestrator.log_store import load_orchestration_log
from ..utils.orchestrator.pipeline_controller import run_pipeline
from ..utils.orchestrator.run_manager import get_run

logger = logging.getLogger(__name__)


def start_orchestration(
    run_id: str,
    max_iterations: int,
    db: Session,
    start_from_stage: Optional[str] = None,
    custom_directive: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Start the full orchestration pipeline.
    Returns summary dict or error dict.

    start_from_stage: if provided, skip all stages before it.
    custom_directive: if provided, prepended to agent tasks.
    """
    if validate_run_id(run_id):
        return {"error": "run_not_found", "detail": "Run not found"}

    if max_iterations < 1 or max_iterations > 10:
        return {"error": "invalid_max_iterations", "detail": "max_iterations must be 1-10"}

    if start_from_stage and start_from_stage not in ALL_STAGES:
        return {
            "error": "invalid_start_from_stage",
            "detail": f"Invalid stage name: '{start_from_stage}'. Valid stages: {ALL_STAGES}",
        }

    run = get_run(db, run_id)
    if not run:
        return {"error": "run_not_found", "detail": "Run not found"}

    result = run_pipeline(
        run_id,
        max_iterations,
        db,
        start_from_stage=start_from_stage,
        custom_directive=custom_directive,
    )

    # Map first-stage prerequisite failures to 400
    if result.get("status") == "failed" and result.get("failed_stage") == "loading_repo_artifacts":
        # Check if it was artifacts_missing - we'd need to pass that through
        # For now, the pipeline returns failed. The route can check completed_stages.
        pass

    return result


def get_orchestration_status(run_id: str, db: Session) -> Optional[Dict[str, Any]]:
    """Get orchestration status summary."""
    if validate_run_id(run_id):
        return None

    run = get_run(db, run_id)
    if not run:
        return None

    entries = load_orchestration_log(run_id)
    completed_stages = []
    for e in entries:
        if isinstance(e, dict) and e.get("status") == "completed":
            completed_stages.append(e.get("stage", ""))
    completed_stages = list(dict.fromkeys(completed_stages))  # preserve order, dedupe

    failed_stage = None
    for e in reversed(entries):
        if isinstance(e, dict) and e.get("status") == "failed":
            failed_stage = e.get("stage")
            break

    return {
        "run_id": run_id,
        "status": run.status,
        "current_iteration": run.current_iteration or 1,
        "completed_stages": completed_stages,
        "failed_stage": failed_stage,
    }


def get_orchestration_log(run_id: str) -> Optional[List[Dict[str, Any]]]:
    """Get orchestration log entries."""
    if validate_run_id(run_id):
        return None
    return load_orchestration_log(run_id)
