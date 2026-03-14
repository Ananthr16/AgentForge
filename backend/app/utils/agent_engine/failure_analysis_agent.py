"""FailureAnalysisAgent."""

from typing import Any, Dict, Optional

from ...config import config
from ...utils.memory_engine.iteration_memory_manager import save_iteration_memory
from .base_agent import BaseAgent


class FailureAnalysisAgent(BaseAgent):
    agent_name = "FailureAnalysisAgent"
    default_stage = "failure_analysis"
    default_task = "Analyze test failures and identify root causes."
    artifact_filename = "failure_analysis.json"

    def _update_memory(
        self,
        run_memory: Optional[dict],
        iter_memory: Optional[dict],
        artifact: dict,
        iteration: Optional[int],
    ) -> None:
        if not iter_memory or iteration is None:
            return
        iter_memory["failure_analysis"] = artifact
        run_path = config.RUN_STORAGE_PATH / self.run_id
        save_iteration_memory(run_path, iteration, iter_memory)
