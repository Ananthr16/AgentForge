"""Common agent definitions."""

from typing import Any, Dict, Optional

AGENT_ARTIFACT_MAP = {
    "RepoAnalysisAgent": "repo_analysis.json",
    "TestStrategyAgent": "test_strategy.json",
    "TestGenerationAgent": "generated_tests.json",
    "FailureAnalysisAgent": "failure_analysis.json",
    "RefinementAgent": "refinement_decision.json",
    "RepairPlanAgent": "repair_plan.json",
    "PromptGenerationAgent": "cursor_prompt.json",
}

# Output schema hints per agent (for validation)
OUTPUT_SCHEMA_KEYS = {
    "RepoAnalysisAgent": ["architecture_summary", "modules", "risk_areas", "testing_targets"],
    "TestStrategyAgent": ["test_strategy", "coverage_map", "priority_routes", "fixtures_needed"],
    "TestGenerationAgent": ["tests", "assumptions"],
    "FailureAnalysisAgent": ["failure_clusters", "root_causes", "environment_issues", "code_issues"],
    "RefinementAgent": ["iteration_required", "reason", "recommended_focus", "coverage_gaps"],
    "RepairPlanAgent": ["issues", "recommended_fixes", "validation_steps"],
    "PromptGenerationAgent": ["cursor_prompt", "summary"],
}


def get_artifact_filename(agent_name: str) -> str:
    """Get artifact filename for agent."""
    return AGENT_ARTIFACT_MAP.get(agent_name, "output.json")


LIST_KEYS = {
    "modules", "risk_areas", "testing_targets", "coverage_map", "priority_routes",
    "fixtures_needed", "tests", "assumptions", "failure_clusters", "root_causes",
    "environment_issues", "code_issues", "recommended_focus", "coverage_gaps",
    "issues", "recommended_fixes", "validation_steps",
}


def normalize_artifact(agent_name: str, data: Dict[str, Any]) -> Dict[str, Any]:
    """Ensure artifact has expected top-level keys. Fill missing with defaults. Keys in deterministic order."""
    keys = OUTPUT_SCHEMA_KEYS.get(agent_name, [])
    result = {}
    for k in keys:
        result[k] = data.get(k) if k in data else ([] if k in LIST_KEYS else "")
    # Preserve any extra keys from model output, appended in sorted order
    extra = sorted(k for k in data if k not in keys)
    for k in extra:
        result[k] = data[k]
    return result
