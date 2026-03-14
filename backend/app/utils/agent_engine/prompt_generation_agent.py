"""PromptGenerationAgent."""

from typing import Any, Dict, Optional

from ...config import config
from ...utils.memory_engine.run_memory_manager import save_run_memory
from .base_agent import BaseAgent


class PromptGenerationAgent(BaseAgent):
    agent_name = "PromptGenerationAgent"
    default_stage = "prompt_generation"
    default_task = "Generate a Cursor prompt for the repair plan."
    artifact_filename = "cursor_prompt.json"

    def _update_memory(
        self,
        run_memory: Optional[dict],
        iter_memory: Optional[dict],
        artifact: dict,
        iteration: Optional[int],
    ) -> None:
        if not run_memory:
            return
        prompt = artifact.get("cursor_prompt") or ""
        if prompt:
            fo = run_memory.get("final_outputs") or {}
            fo["cursor_prompt"] = prompt
            run_memory["final_outputs"] = fo
            run_path = config.RUN_STORAGE_PATH / self.run_id
            save_run_memory(run_path, run_memory)
