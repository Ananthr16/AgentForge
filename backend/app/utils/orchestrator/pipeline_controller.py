"""Pipeline controller - execute stages in order with iteration loop."""

import logging
from typing import Any, Dict, List, Optional, Set

from sqlalchemy.orm import Session

from .common import ALL_STAGES, STAGES_FINAL, STAGES_INITIAL, STAGES_ITERATION_LOOP, STATUS_COMPLETED, STATUS_FAILED
from .iteration_controller import create_next_iteration, should_continue_iterating
from .log_store import load_orchestration_log, log_stage_end, log_stage_start
from .run_manager import get_run, sync_run_memory_stage, update_run_iteration, update_run_status
from .stage_scheduler import run_stage

logger = logging.getLogger(__name__)


def _get_previously_completed_stages(run_id: str) -> List[str]:
    """Load completed stages from the existing orchestration log (for re-run support)."""
    entries = load_orchestration_log(run_id)
    completed: List[str] = []
    seen: Set[str] = set()
    for e in entries:
        if isinstance(e, dict) and e.get("status") == "completed":
            stage = e.get("stage", "")
            if stage and stage not in seen:
                completed.append(stage)
                seen.add(stage)
    return completed


def _build_skip_set(start_from_stage: str) -> Set[str]:
    """Return set of stages that should be skipped when starting from a given stage."""
    skip: Set[str] = set()
    all_ordered = STAGES_INITIAL + [s for s in STAGES_FINAL if s != "completed"]
    for s in all_ordered:
        if s == start_from_stage:
            break
        skip.add(s)
    return skip


def run_pipeline(
    run_id: str,
    max_iterations: int,
    db: Session,
    start_from_stage: Optional[str] = None,
    custom_directive: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Execute the full orchestration pipeline synchronously.
    Returns summary dict with run_id, status, final_stage, iterations_completed, etc.

    start_from_stage: if provided, skip all stages before it and populate
        completed_stages from the existing orchestration log.
    custom_directive: if provided, passed through to run_stage() for agent stages.
    """
    run = get_run(db, run_id)
    if not run:
        return {"error": "run_not_found", "detail": "Run not found"}

    current_iteration = run.current_iteration or 1
    completed_stages: List[str] = []
    failed_stage: Optional[str] = None

    # Determine which stages to skip when re-running from a specific stage
    skip_stages: Set[str] = set()
    if start_from_stage:
        skip_stages = _build_skip_set(start_from_stage)
        # Pre-populate completed_stages from previous orchestration log for skipped stages
        prev_completed = _get_previously_completed_stages(run_id)
        for s in prev_completed:
            if s in skip_stages:
                completed_stages.append(s)
        logger.info(
            "Re-running from stage '%s' — skipping %d stages, %d pre-populated as completed",
            start_from_stage, len(skip_stages), len(completed_stages),
        )

    # Phase 1: Initial stages (through first refinement)
    for stage in STAGES_INITIAL:
        if stage in skip_stages:
            continue

        update_run_status(db, run_id, stage)
        sync_run_memory_stage(run_id, stage)
        log_stage_start(run_id, stage, current_iteration)

        result = run_stage(run_id, stage, current_iteration, db, custom_directive=custom_directive)

        if "error" in result:
            failed_stage = stage
            err_detail = result.get("detail", "Stage failed")
            update_run_status(db, run_id, STATUS_FAILED)
            sync_run_memory_stage(run_id, STATUS_FAILED)
            log_stage_end(
                run_id, stage, current_iteration,
                status="failed",
                error=err_detail,
            )
            return {
                "run_id": run_id,
                "status": STATUS_FAILED,
                "final_stage": stage,
                "failed_stage": failed_stage,
                "error": result.get("error"),
                "detail": err_detail,
                "iterations_completed": 0,  # No full iteration completed when failing in initial phase
                "completed_stages": completed_stages,
            }

        completed_stages.append(stage)
        log_stage_end(run_id, stage, current_iteration, status="completed", message="")

    # Phase 2: Iteration loop
    while True:
        should_loop, _ = should_continue_iterating(run_id, current_iteration, max_iterations)
        if not should_loop:
            break

        iter_result = create_next_iteration(run_id, db)
        if "error" in iter_result:
            failed_stage = "create_iteration"
            err_detail = iter_result.get("detail", "Iteration creation failed")
            update_run_status(db, run_id, STATUS_FAILED)
            sync_run_memory_stage(run_id, STATUS_FAILED)
            log_stage_end(
                run_id, "create_iteration", current_iteration,
                status="failed",
                error=err_detail,
            )
            return {
                "run_id": run_id,
                "status": STATUS_FAILED,
                "final_stage": "create_iteration",
                "failed_stage": failed_stage,
                "error": iter_result.get("error"),
                "detail": err_detail,
                "iterations_completed": current_iteration,
                "completed_stages": completed_stages,
            }

        current_iteration = iter_result.get("iteration", current_iteration + 1)
        update_run_iteration(db, run_id, current_iteration)

        for stage in STAGES_ITERATION_LOOP:
            update_run_status(db, run_id, stage)
            sync_run_memory_stage(run_id, stage)
            log_stage_start(run_id, stage, current_iteration)

            result = run_stage(run_id, stage, current_iteration, db, custom_directive=custom_directive)

            if "error" in result:
                failed_stage = stage
                err_detail = result.get("detail", "Stage failed")
                update_run_status(db, run_id, STATUS_FAILED)
                sync_run_memory_stage(run_id, STATUS_FAILED)
                log_stage_end(
                    run_id, stage, current_iteration,
                    status="failed",
                    error=err_detail,
                )
                return {
                    "run_id": run_id,
                    "status": STATUS_FAILED,
                    "final_stage": stage,
                    "failed_stage": failed_stage,
                    "error": result.get("error"),
                    "detail": err_detail,
                    "iterations_completed": current_iteration,
                    "completed_stages": completed_stages,
                }

            completed_stages.append(stage)
            log_stage_end(run_id, stage, current_iteration, status="completed", message="")

    # Phase 3: Final stages
    for stage in STAGES_FINAL:
        if stage in skip_stages:
            continue

        if stage == "completed":
            update_run_status(db, run_id, STATUS_COMPLETED)
            sync_run_memory_stage(run_id, STATUS_COMPLETED)
            completed_stages.append("completed")
            break

        update_run_status(db, run_id, stage)
        sync_run_memory_stage(run_id, stage)
        log_stage_start(run_id, stage, current_iteration)

        result = run_stage(run_id, stage, current_iteration, db, custom_directive=custom_directive)

        if "error" in result:
            failed_stage = stage
            err_detail = result.get("detail", "Stage failed")
            update_run_status(db, run_id, STATUS_FAILED)
            sync_run_memory_stage(run_id, STATUS_FAILED)
            log_stage_end(
                run_id, stage, current_iteration,
                status="failed",
                error=err_detail,
            )
            return {
                "run_id": run_id,
                "status": STATUS_FAILED,
                "final_stage": stage,
                "failed_stage": failed_stage,
                "error": result.get("error"),
                "detail": err_detail,
                "iterations_completed": current_iteration,
                "completed_stages": completed_stages,
            }

        completed_stages.append(stage)
        log_stage_end(run_id, stage, current_iteration, status="completed", message="")

    return {
        "run_id": run_id,
        "status": STATUS_COMPLETED,
        "final_stage": "completed",
        "iterations_completed": current_iteration,
        "completed_stages": completed_stages,
    }
