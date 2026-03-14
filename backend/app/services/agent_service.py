"""Agent service - invoke agents and save artifacts."""

import logging
from pathlib import Path
from typing import Any, Dict, Optional, Type

from ..config import config
from ..utils.agent_engine.base_agent import BaseAgent
from ..utils.agent_engine.failure_analysis_agent import FailureAnalysisAgent
from ..utils.agent_engine.prompt_generation_agent import PromptGenerationAgent
from ..utils.agent_engine.refinement_agent import RefinementAgent
from ..utils.agent_engine.repair_plan_agent import RepairPlanAgent
from ..utils.agent_engine.repo_analysis_agent import RepoAnalysisAgent
from ..utils.agent_engine.test_generation_agent import TestGenerationAgent
from ..utils.agent_engine.test_strategy_agent import TestStrategyAgent
from ..utils.memory_engine.iteration_memory_manager import load_iteration_memory
from ..utils.memory_engine.run_memory_manager import load_run_memory
from .retrieval_service import query_retrieval

logger = logging.getLogger(__name__)

AGENT_CLASSES: Dict[str, Type[BaseAgent]] = {
    "RepoAnalysisAgent": RepoAnalysisAgent,
    "TestStrategyAgent": TestStrategyAgent,
    "TestGenerationAgent": TestGenerationAgent,
    "FailureAnalysisAgent": FailureAnalysisAgent,
    "RefinementAgent": RefinementAgent,
    "RepairPlanAgent": RepairPlanAgent,
    "PromptGenerationAgent": PromptGenerationAgent,
}

# Agents that require iteration context
AGENTS_REQUIRING_ITERATION = {"TestStrategyAgent", "FailureAnalysisAgent", "RefinementAgent"}


def _run_path(run_id: str) -> Path:
    return config.RUN_STORAGE_PATH / run_id


def invoke_agent(
    run_id: str,
    agent_name: str,
    iteration: Optional[int] = None,
    query: Optional[str] = None,
    task_override: Optional[str] = None,
    max_retrieval_results: int = 8,
) -> Dict[str, Any]:
    """
    Invoke an agent. Returns {"artifact": ..., "artifact_path": ...} or {"error": ..., "detail": ...}.
    """
    run_path = _run_path(run_id)
    if not run_path.exists():
        return {"error": "run_not_found", "detail": "Run not found"}

    agent_cls = AGENT_CLASSES.get(agent_name)
    if not agent_cls:
        return {"error": "unsupported_agent", "detail": f"Unsupported agent: {agent_name}"}

    if agent_name in AGENTS_REQUIRING_ITERATION and iteration is None:
        return {"error": "iteration_required", "detail": f"{agent_name} requires iteration"}

    run_memory = load_run_memory(run_path)
    if not run_memory:
        return {"error": "memory_missing", "detail": "Run memory not found"}

    iter_memory = None
    if iteration is not None:
        if iteration < 1:
            return {"error": "invalid_iteration", "detail": "Iteration must be >= 1"}
        iter_memory = load_iteration_memory(run_path, iteration)
        if not iter_memory and agent_name in AGENTS_REQUIRING_ITERATION:
            return {"error": "iteration_not_found", "detail": "Iteration not found"}

    retrieval_results = []
    if query:
        ret_result = query_retrieval(
            run_id,
            query=query,
            stage=agent_cls.default_stage,
            max_results=max_retrieval_results,
        )
        if "error" in ret_result:
            return {"error": "retrieval_failed", "detail": ret_result.get("detail", "Retrieval failed")}
        retrieval_results = ret_result.get("results") or []

    agent = agent_cls(run_id)
    return agent.run(
        run_memory=run_memory,
        iter_memory=iter_memory,
        retrieval_results=retrieval_results,
        task_override=task_override,
        iteration=iteration,
        query=query,
        max_retrieval_results=max_retrieval_results,
    )
