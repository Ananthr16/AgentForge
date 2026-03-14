"""RepoAnalysisAgent."""

from typing import Any, Dict, Optional

from ...config import config
from .base_agent import BaseAgent


class RepoAnalysisAgent(BaseAgent):
    agent_name = "RepoAnalysisAgent"
    default_stage = "test_generation"
    default_task = "Analyze the repository structure and produce an architecture summary."
    artifact_filename = "repo_analysis.json"

    def _update_memory(
        self,
        run_memory: Optional[dict],
        iter_memory: Optional[dict],
        artifact: dict,
        iteration: Optional[int],
    ) -> None:
        if not run_memory:
            return
        summary = artifact.get("architecture_summary") or ""
        if summary:
            gc = run_memory.get("global_context") or {}
            gc["repo_analysis_summary"] = summary
            run_memory["global_context"] = gc
            from ...utils.memory_engine.run_memory_manager import save_run_memory
            save_run_memory(config.RUN_STORAGE_PATH / self.run_id, run_memory)
