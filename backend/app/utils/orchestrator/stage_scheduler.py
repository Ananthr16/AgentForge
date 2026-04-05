"""Map stages to service calls and execute them."""

from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from ...services.agent_service import invoke_agent
from ...services.execution_service import prepare_execution, run_execution
from ...services.memory_service import load_repo_artifacts_into_memory
from ...services.retrieval_service import build_retrieval_index
from .common import AGENT_STAGES


def run_stage(
    run_id: str,
    stage: str,
    iteration: Optional[int],
    db: Session,
    custom_directive: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Execute a single stage. Returns result dict.
    On success: result has no "error" key.
    On failure: result has "error" and "detail" keys.

    custom_directive: if provided and the stage is an agent stage,
        passed as task_override to prepend to the agent's default task.
    """
    # Build task_override for agent stages only
    task_override = custom_directive if (custom_directive and stage in AGENT_STAGES) else None

    if stage == "loading_repo_artifacts":
        result = load_repo_artifacts_into_memory(run_id, db)
        if result is None:
            return {"error": "run_not_found", "detail": "Run not found"}
        if "error" in result:
            return result
        return {}

    if stage == "building_retrieval_index":
        result = build_retrieval_index(run_id)
        if "error" in result:
            return result
        return {}

    if stage == "repo_analysis":
        return invoke_agent(run_id, "RepoAnalysisAgent", iteration=None, task_override=task_override)

    if stage == "test_strategy":
        return invoke_agent(run_id, "TestStrategyAgent", iteration=iteration, task_override=task_override)

    if stage == "test_generation":
        return invoke_agent(run_id, "TestGenerationAgent", iteration=iteration, task_override=task_override)

    if stage == "execution_prepare":
        if iteration is None:
            iteration = 1
        return prepare_execution(run_id, iteration)

    if stage == "execution_run":
        if iteration is None:
            iteration = 1
        return run_execution(run_id, iteration)

    if stage == "failure_analysis":
        return invoke_agent(run_id, "FailureAnalysisAgent", iteration=iteration, task_override=task_override)

    if stage == "refinement":
        return invoke_agent(run_id, "RefinementAgent", iteration=iteration, task_override=task_override)

    if stage == "repair_plan":
        return invoke_agent(run_id, "RepairPlanAgent", iteration=iteration, task_override=task_override)

    if stage == "prompt_generation":
        return invoke_agent(run_id, "PromptGenerationAgent", iteration=iteration, task_override=task_override)

    if stage == "completed":
        return {}

    return {"error": "unknown_stage", "detail": f"Unknown stage: {stage}"}
