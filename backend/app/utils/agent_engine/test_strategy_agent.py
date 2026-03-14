"""TestStrategyAgent."""

from typing import Any, Dict, Optional

from ...config import config
from ...utils.memory_engine.iteration_memory_manager import save_iteration_memory
from .base_agent import BaseAgent


class TestStrategyAgent(BaseAgent):
    agent_name = "TestStrategyAgent"
    default_stage = "test_generation"
    default_task = "Design a test strategy and coverage map for the repository."
    artifact_filename = "test_strategy.json"

    def _update_memory(
        self,
        run_memory: Optional[dict],
        iter_memory: Optional[dict],
        artifact: dict,
        iteration: Optional[int],
    ) -> None:
        if not iter_memory or iteration is None:
            return
        strategy = artifact.get("test_strategy") or ""
        if strategy:
            iter_memory["strategy_summary"] = strategy
            run_path = config.RUN_STORAGE_PATH / self.run_id
            save_iteration_memory(run_path, iteration, iter_memory)
