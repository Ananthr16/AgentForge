"""Common orchestration constants and helpers."""

from pathlib import Path
from typing import Optional

from ...config import config


# Pipeline stage names (ordered)
STAGES_INITIAL = [
    "loading_repo_artifacts",
    "building_retrieval_index",
    "repo_analysis",
    "test_strategy",
    "test_generation",
    "execution_prepare",
    "execution_run",
    "failure_analysis",
    "refinement",
]

STAGES_ITERATION_LOOP = [
    "test_strategy",
    "test_generation",
    "execution_prepare",
    "execution_run",
    "failure_analysis",
    "refinement",
]

STAGES_FINAL = [
    "repair_plan",
    "prompt_generation",
    "completed",
]

# All valid stage names (union of all phases, in pipeline order)
ALL_STAGES = STAGES_INITIAL + [s for s in STAGES_FINAL if s != "completed"]

# Agent stages (where custom_directive / task_override applies)
AGENT_STAGES = {
    "repo_analysis",
    "test_strategy",
    "test_generation",
    "failure_analysis",
    "refinement",
    "repair_plan",
    "prompt_generation",
}

# Run status values
STATUS_INITIALIZED = "initialized"
STATUS_COMPLETED = "completed"
STATUS_FAILED = "failed"


def get_orchestration_dir(run_id: str) -> Path:
    """Get orchestration directory for a run."""
    return config.RUN_STORAGE_PATH / run_id / "orchestration"


def validate_run_id(run_id: str) -> Optional[str]:
    """Validate run_id. Returns error code or None."""
    if not run_id or not isinstance(run_id, str):
        return "run_not_found"
    if ".." in run_id or "/" in run_id or "\\" in run_id:
        return "run_not_found"
    return None
