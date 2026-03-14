"""RefinementAgent."""

import re
from typing import Any, Dict, List, Optional

from ...config import config
from ...utils.memory_engine.iteration_memory_manager import save_iteration_memory
from .base_agent import BaseAgent

# Keywords indicating test assumption/setup errors (not repo bugs) -> force iteration
_TEST_ASSUMPTION_INDICATORS = [
    r"assum(e|ed|ing|ption)",
    r"missing\s+(setup|state|fixture|data)",
    r"no\s+(setup|fixture|state)",
    r"nonexistent\s+data",
    r"pre[- ]?existing\s+data",
    r"create\s+(first|before)\s+(read|update|delete|get)",
    r"create\s+.*\s+(read|update|delete|get)",  # e.g. "create first before read"
    r"prerequisite\s+(resource|data|entity)",
    r"expected\s+200\s+.*\s+(404|received\s+404)",
    r"404\s+.*\s+expected\s+200",
    r"resource\s+not\s+found.*happy",
    r"fixture|setup\s+before\s+read",
    r"state[- ]?aware\s+crud",
    r"crud\s+.*\s+create\s+first",
]


def _text_indicates_test_assumption(text: str) -> bool:
    """Return True if text clearly indicates generated test assumption/setup errors."""
    if not text or not isinstance(text, str):
        return False
    for pattern in _TEST_ASSUMPTION_INDICATORS:
        if re.search(pattern, text, re.IGNORECASE):
            return True
    return False


def _failure_analysis_indicates_test_assumption(
    failure_analysis: Optional[dict],
    execution_results: Optional[dict],
) -> bool:
    """Return True if failure_analysis or execution_results indicate test assumption/setup errors."""
    def collect_text(obj: Any) -> List[str]:
        out: List[str] = []
        if isinstance(obj, str):
            out.append(obj.lower())
        elif isinstance(obj, dict):
            for v in obj.values():
                out.extend(collect_text(v))
        elif isinstance(obj, list):
            for item in obj:
                out.extend(collect_text(item))
        return out

    if failure_analysis and isinstance(failure_analysis, dict):
        text = " ".join(collect_text(failure_analysis))
        if _text_indicates_test_assumption(text):
            return True

    failure_snippet = (execution_results or {}).get("failure_snippet")
    if _text_indicates_test_assumption(str(failure_snippet or "")):
        return True
    return False


class RefinementAgent(BaseAgent):
    agent_name = "RefinementAgent"
    default_stage = "refinement"
    default_task = "Refine tests based on failure analysis and coverage gaps."
    artifact_filename = "refinement_decision.json"

    def _post_process_artifact(
        self,
        artifact: dict,
        iter_memory: Optional[dict],
    ) -> dict:
        """Force iteration_required=true when failure_analysis or execution_results indicate test assumption/setup errors."""
        mem = iter_memory or {}
        if _failure_analysis_indicates_test_assumption(
            mem.get("failure_analysis"),
            mem.get("execution_results"),
        ):
            artifact = dict(artifact)
            artifact["iteration_required"] = True
            if not artifact.get("reason"):
                artifact["reason"] = "Failure analysis indicates test assumption or missing setup; refinement required."
            rec = list(artifact.get("recommended_focus") or [])
            for item in [
                "add setup/fixtures before read tests",
                "generate state-aware CRUD tests",
                "distinguish not-found tests from happy-path tests",
            ]:
                if item not in rec:
                    rec.append(item)
            artifact["recommended_focus"] = rec
        return artifact

    def _update_memory(
        self,
        run_memory: Optional[dict],
        iter_memory: Optional[dict],
        artifact: dict,
        iteration: Optional[int],
    ) -> None:
        if not iter_memory or iteration is None:
            return
        iter_memory["refinement_decision"] = artifact
        gaps = artifact.get("coverage_gaps") or []
        if gaps:
            iter_memory["coverage_gaps"] = gaps
        run_path = config.RUN_STORAGE_PATH / self.run_id
        save_iteration_memory(run_path, iteration, iter_memory)
