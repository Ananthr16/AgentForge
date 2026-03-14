"""Map stages to service calls and execute them."""

from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from ...services.agent_service import invoke_agent
from ...services.execution_service import prepare_execution, run_execution
from ...services.memory_service import load_repo_artifacts_into_memory
from ...services.retrieval_service import build_retrieval_index


def run_stage(
    run_id: str,
    stage: str,
    iteration: Optional[int],
    db: Session,
) -> Dict[str, Any]:
    """
    Execute a single stage. Returns result dict.
    On success: result has no "error" key.
    On failure: result has "error" and "detail" keys.
    """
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
        return invoke_agent(run_id, "RepoAnalysisAgent", iteration=None)

    if stage == "test_strategy":
        return invoke_agent(run_id, "TestStrategyAgent", iteration=iteration)

    if stage == "test_generation":
        return invoke_agent(run_id, "TestGenerationAgent", iteration=iteration)

    if stage == "execution_prepare":
        if iteration is None:
            iteration = 1
        return prepare_execution(run_id, iteration)

    if stage == "execution_run":
        if iteration is None:
            iteration = 1
        return run_execution(run_id, iteration)

    if stage == "failure_analysis":
        return invoke_agent(run_id, "FailureAnalysisAgent", iteration=iteration)

    if stage == "refinement":
        return invoke_agent(run_id, "RefinementAgent", iteration=iteration)

    if stage == "repair_plan":
        return invoke_agent(run_id, "RepairPlanAgent", iteration=iteration)

    if stage == "prompt_generation":
        return invoke_agent(run_id, "PromptGenerationAgent", iteration=iteration)

    if stage == "completed":
        return {}

    return {"error": "unknown_stage", "detail": f"Unknown stage: {stage}"}
