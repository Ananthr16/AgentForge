"""Pipeline controller - execute stages in order with iteration loop."""

import logging
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from .common import STAGES_FINAL, STAGES_INITIAL, STAGES_ITERATION_LOOP, STATUS_COMPLETED, STATUS_FAILED
from .iteration_controller import create_next_iteration, should_continue_iterating
from .log_store import log_stage_end, log_stage_start
from .run_manager import get_run, sync_run_memory_stage, update_run_iteration, update_run_status
from .stage_scheduler import run_stage

logger = logging.getLogger(__name__)


def run_pipeline(
    run_id: str,
    max_iterations: int,
    db: Session,
) -> Dict[str, Any]:
    """
    Execute the full orchestration pipeline synchronously.
    Returns summary dict with run_id, status, final_stage, iterations_completed, etc.
    """
    run = get_run(db, run_id)
    if not run:
        return {"error": "run_not_found", "detail": "Run not found"}

    current_iteration = run.current_iteration or 1
    completed_stages: List[str] = []
    failed_stage: Optional[str] = None

    # Phase 1: Initial stages (through first refinement)
    for stage in STAGES_INITIAL:
        update_run_status(db, run_id, stage)
        sync_run_memory_stage(run_id, stage)
        log_stage_start(run_id, stage, current_iteration)

        result = run_stage(run_id, stage, current_iteration, db)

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

            result = run_stage(run_id, stage, current_iteration, db)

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
        if stage == "completed":
            update_run_status(db, run_id, STATUS_COMPLETED)
            sync_run_memory_stage(run_id, STATUS_COMPLETED)
            completed_stages.append("completed")
            break

        update_run_status(db, run_id, stage)
        sync_run_memory_stage(run_id, stage)
        log_stage_start(run_id, stage, current_iteration)

        result = run_stage(run_id, stage, current_iteration, db)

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
