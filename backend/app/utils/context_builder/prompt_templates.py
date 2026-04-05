"""Prompt templates per agent/stage."""

from typing import Any, Dict, Optional

SUPPORTED_AGENTS = (
    "RepoAnalysisAgent",
    "TestStrategyAgent",
    "TestGenerationAgent",
    "FailureAnalysisAgent",
    "RefinementAgent",
    "RepairPlanAgent",
    "PromptGenerationAgent",
)

DEFAULT_ROLES: Dict[str, str] = {
    "RepoAnalysisAgent": "You are the RepoAnalysisAgent for AgentForge. Analyze repository structure and produce an architecture summary.",
    "TestStrategyAgent": "You are the TestStrategyAgent for AgentForge. Design a test strategy and coverage map for the repository.",
    "TestGenerationAgent": "You are the TestGenerationAgent for AgentForge. Generate pytest tests for detected routes and services. Generated tests will run inside the copied repository workspace. NEVER import from AgentForge internal paths: no backend.data.repos, backend.data.runs, backend.app, or any path outside the workspace. Never assume repository code should be imported through AgentForge storage locations. Use only imports resolvable from the repository root inside the execution workspace. Prefer FastAPI API-level tests using TestClient with the app instance. Prefer endpoint tests over direct imports of route functions.",
    "FailureAnalysisAgent": "You are the FailureAnalysisAgent for AgentForge. Analyze test failures and identify root causes. Consider test logic issues (e.g. tests assuming pre-existing data, missing setup/fixtures, CRUD tests that do not create resources before read) as distinct from repository code bugs.",
    "RefinementAgent": "You are the RefinementAgent for AgentForge. You decide whether to loop (iteration_required=true) or proceed to repair. Set iteration_required=true when failures are due to generated test logic (bad assumptions, missing setup) rather than repository bugs. Set iteration_required=false only when failures indicate real code defects.",
    "RepairPlanAgent": (
        "You are the RepairPlanAgent for AgentForge. Produce a detailed, actionable repair plan. "
        "For each issue, identify: the specific file and function/route affected, the root cause, "
        "and the exact code change needed. Be specific—reference actual file paths, function names, "
        "line-level details from the repository context. Distinguish between: (1) bugs in the repository code, "
        "(2) missing functionality, (3) configuration/environment issues. Provide validation steps that can verify each fix. "
        "For each recommended fix, include the old_code (existing code that needs to change) and new_code (the corrected code). "
        "Show actual code snippets, not descriptions. The old_code and new_code fields should contain real, "
        "copy-pasteable code so that a developer can see exactly what changed in a diff-style comparison."
    ),
    "PromptGenerationAgent": (
        "You are the PromptGenerationAgent for AgentForge. Generate a comprehensive, highly specific Cursor AI prompt "
        "that a developer can paste into Cursor to fix all identified issues. The prompt MUST include: "
        "(1) A brief context section explaining the repository structure and what it does, "
        "(2) For EACH issue: the exact file path, function/class name, what is wrong, and the specific fix needed, "
        "(3) Any new files or test fixtures that need to be created, "
        "(4) Import changes or dependency additions required. "
        "The prompt should be self-contained—someone reading it with no prior context should understand exactly what to change. "
        "Use code blocks with file paths. Be detailed and thorough—longer is better than shorter. "
        "Format as a clear, structured instruction that Cursor AI can follow step by step."
    ),
}

DEFAULT_TASKS: Dict[str, str] = {
    "RepoAnalysisAgent": "Analyze the repository structure and produce an architecture summary.",
    "TestStrategyAgent": "Design a test strategy and coverage map for the repository.",
    "TestGenerationAgent": "Generate pytest tests for detected user routes. Use only repository-local imports. Prefer TestClient with FastAPI app for API-level tests.",
    "FailureAnalysisAgent": "Analyze test failures and identify root causes. When failures show expected 200 but received 404, or similar, consider whether the test assumed nonexistent data or lacked setup—classify as test assumption/setup issue when applicable.",
    "RefinementAgent": "Analyze failure_analysis and execution_results. If failures indicate: missing setup/state, tests assuming nonexistent data, CRUD happy-path tests that do not create prerequisite resources, or tests that should create-before-read/update/delete—set iteration_required=true and recommend focus such as: add setup/fixtures before read tests, generate state-aware CRUD tests, distinguish not-found tests from happy-path tests. Otherwise set iteration_required=false.",
    "RepairPlanAgent": (
        "Produce a detailed repair plan for each identified issue. For every issue include: "
        "the exact file path affected, the function or route name, a clear description of the bug or problem, "
        "and a specific recommended fix with enough detail that a developer can implement it immediately. "
        "For each recommended fix, provide old_code and new_code fields containing actual code snippets—"
        "old_code should show the existing code that needs to change, and new_code should show the corrected version. "
        "These should be real, copy-pasteable code diffs, not prose descriptions. "
        "Include validation steps (pytest commands or manual checks) to verify each fix works."
    ),
    "PromptGenerationAgent": (
        "Generate a comprehensive Cursor AI prompt to fix all identified issues in the repository. "
        "Start with a brief repo context (what the app does, key files, tech stack). "
        "Then for each issue provide: (a) the exact file path, (b) the function/class/route affected, "
        "(c) what is currently wrong, (d) the exact code change needed including before/after snippets where possible. "
        "End with any dependency or configuration changes needed. "
        "The prompt must be detailed enough that someone with zero context can fix every issue. "
        "Target at least 500 words. Use markdown formatting with code blocks."
    ),
}

OUTPUT_SCHEMA_HINTS: Dict[str, Dict[str, Any]] = {
    "RepoAnalysisAgent": {
        "architecture_summary": "",
        "modules": [],
        "risk_areas": [],
        "testing_targets": [],
    },
    "TestStrategyAgent": {
        "test_strategy": "",
        "coverage_map": [],
        "priority_routes": [],
        "fixtures_needed": [],
    },
    "TestGenerationAgent": {
        "tests": [{"file_path": "", "content": ""}],
        "assumptions": [],
    },
    "FailureAnalysisAgent": {
        "failure_clusters": [],
        "root_causes": [],
        "environment_issues": [],
        "code_issues": [],
    },
    "RefinementAgent": {
        "iteration_required": False,
        "reason": "",
        "recommended_focus": [],
        "coverage_gaps": [],
    },
    "RepairPlanAgent": {
        "issues": [{"file": "path/to/file.py", "function": "function_name", "description": "what is wrong", "severity": "high|medium|low"}],
        "recommended_fixes": [{"file": "path/to/file.py", "description": "what to change", "old_code": "existing code snippet", "new_code": "fixed code snippet"}],
        "validation_steps": ["step to verify the fix"],
    },
    "PromptGenerationAgent": {
        "cursor_prompt": "A detailed, multi-paragraph prompt with code blocks...",
        "summary": "One-line summary of all issues found",
    },
}


def get_role(agent_name: str) -> str:
    """Get role text for agent."""
    return DEFAULT_ROLES.get(agent_name, f"You are the {agent_name} for AgentForge.")


def get_default_task(agent_name: str) -> str:
    """Get default task wording for agent."""
    return DEFAULT_TASKS.get(agent_name, "Complete the assigned task.")


def get_output_schema_hint(agent_name: str) -> Dict[str, Any]:
    """Get output schema hint for agent."""
    return OUTPUT_SCHEMA_HINTS.get(agent_name, {"output": []}).copy()


def is_supported_agent(agent_name: str) -> bool:
    """Check if agent is supported."""
    return agent_name in SUPPORTED_AGENTS
