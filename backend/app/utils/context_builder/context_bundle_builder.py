"""Build context bundle from run memory, iteration, and retrieval."""

from typing import Any, Dict, List, Optional

from .memory_injector import build_memory_summary
from .prompt_templates import get_output_schema_hint, get_role
from .retrieval_injector import compact_retrieval_results
from .task_builder import build_task_section
from .token_budget_manager import apply_budget

GLOBAL_CONSTRAINTS = [
    "Target repositories are Python FastAPI backends.",
    "Testing framework is pytest.",
    "Do not invent missing files or infrastructure.",
    "Use only the provided repository context and retrieved evidence.",
    "Be deterministic and evidence-based.",
]

TEST_GENERATION_IMPORT_RULES = [
    "Generated tests run inside the copied repository workspace.",
    "NEVER import from AgentForge internal paths: no backend.data.repos, backend.data.runs, backend.app.",
    "Never assume repository code should be imported through AgentForge storage locations.",
    "Use only imports resolvable from the repository root inside the execution workspace.",
    "Prefer FastAPI API-level tests using TestClient with the app instance.",
    "Prefer endpoint tests over direct imports of route functions.",
]

REFINEMENT_ITERATION_RULES = [
    "Set iteration_required=true when failure_analysis indicates: missing setup/state, tests assuming nonexistent or pre-existing data, CRUD happy-path tests that do not create prerequisite resources, or tests that should create-before-read/update/delete.",
    "When iteration_required=true, include recommended_focus such as: add setup/fixtures before read tests, generate state-aware CRUD tests, distinguish not-found tests from happy-path tests.",
    "Set iteration_required=false only when failures indicate real repository bugs (code defects), not test logic issues.",
]


def build_iteration_context(iter_memory: Optional[dict]) -> Optional[Dict[str, Any]]:
    """Build compact iteration context from iteration memory."""
    if not iter_memory:
        return None
    return {
        "iteration": iter_memory.get("iteration"),
        "status": iter_memory.get("status"),
        "strategy_summary": iter_memory.get("strategy_summary"),
        "execution_results": iter_memory.get("execution_results"),
        "failure_analysis": iter_memory.get("failure_analysis"),
        "coverage_gaps": iter_memory.get("coverage_gaps") or [],
        "refinement_decision": iter_memory.get("refinement_decision"),
    }


def build_context_bundle(
    run_id: str,
    agent_name: str,
    stage: str,
    iteration: Optional[int],
    run_memory: Optional[dict],
    iter_memory: Optional[dict],
    retrieval_results: List[Dict[str, Any]],
    task: Optional[str],
    max_retrieval_results: int = 8,
) -> Dict[str, Any]:
    """
    Build full context bundle.
    """
    memory_sum = build_memory_summary(run_memory)
    iter_ctx = build_iteration_context(iter_memory)
    task_section = build_task_section(task, agent_name)
    output_hint = get_output_schema_hint(agent_name)

    compact_retrieval = compact_retrieval_results(retrieval_results, max_retrieval_results)

    constraints = list(GLOBAL_CONSTRAINTS)
    if agent_name == "TestGenerationAgent":
        constraints.extend(TEST_GENERATION_IMPORT_RULES)
    if agent_name == "RefinementAgent":
        constraints.extend(REFINEMENT_ITERATION_RULES)

    bundle = {
        "role": {"text": get_role(agent_name)},
        "global_constraints": {"items": constraints},
        "memory_summary": memory_sum,
        "iteration_context": iter_ctx,
        "retrieved_context": compact_retrieval,
        "task": task_section,
        "output_format": {"type": "json", "schema_hint": output_hint},
    }

    bundle = apply_budget(bundle)

    return {
        "run_id": run_id,
        "agent_name": agent_name,
        "stage": stage,
        "iteration": iteration,
        "bundle": bundle,
        "sections": [
            "role",
            "global_constraints",
            "memory_summary",
            "iteration_context",
            "retrieved_context",
            "task",
            "output_format",
        ],
    }
