"""Base agent abstraction."""

import logging
from pathlib import Path
from typing import Any, Dict, Optional

from ...config import config, to_project_relative
from ...utils.bedrock.nova_text import invoke_nova_text
from ...utils.bedrock.response_parser import parse_json_output
from ...utils.context_builder.context_bundle_builder import build_context_bundle
from ...utils.memory_engine.iteration_memory_manager import load_iteration_memory, save_iteration_memory
from ...utils.memory_engine.run_memory_manager import load_run_memory, save_run_memory
from .common import get_artifact_filename, normalize_artifact

logger = logging.getLogger(__name__)


def _run_path(run_id: str) -> Path:
    return config.RUN_STORAGE_PATH / run_id


def _artifacts_dir(run_id: str) -> Path:
    return _run_path(run_id) / "artifacts"


def _save_artifact(run_id: str, filename: str, data: dict) -> bool:
    """Save artifact JSON. Returns True on success."""
    import json
    path = _artifacts_dir(run_id) / filename
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return True
    except (OSError, TypeError) as e:
        logger.warning("Could not save %s: %s", path, e)
        return False


class BaseAgent:
    """Base class for AgentForge agents."""

    agent_name: str = "BaseAgent"
    default_stage: str = "test_generation"
    default_task: str = "Complete the task."
    artifact_filename: str = "output.json"

    def __init__(self, run_id: str):
        self.run_id = run_id

    def run(
        self,
        run_memory: Optional[dict],
        iter_memory: Optional[dict],
        retrieval_results: list,
        task_override: Optional[str] = None,
        iteration: Optional[int] = None,
        query: Optional[str] = None,
        max_retrieval_results: int = 8,
    ) -> Dict[str, Any]:
        """
        Build context, invoke Nova, parse, save, optionally update memory.
        Returns {"artifact": {...}, "artifact_path": "..."} or {"error": "...", "detail": "..."}.
        """
        bundle = build_context_bundle(
            run_id=self.run_id,
            agent_name=self.agent_name,
            stage=self.default_stage,
            iteration=iteration,
            run_memory=run_memory,
            iter_memory=iter_memory,
            retrieval_results=retrieval_results,
            task=task_override or self.default_task,
            max_retrieval_results=max_retrieval_results,
        )

        raw = invoke_nova_text(bundle)
        if not raw:
            return {"error": "model_failed", "detail": "Nova invocation failed or returned empty"}

        parsed = parse_json_output(raw)
        if not parsed or not isinstance(parsed, dict):
            logger.warning("Failed to parse model output. Raw length: %d", len(raw))
            return {"error": "parse_failed", "detail": "Could not parse model output as JSON"}

        artifact = normalize_artifact(self.agent_name, parsed)
        artifact = self._post_process_artifact(artifact, iter_memory)
        filename = get_artifact_filename(self.agent_name)
        if not _save_artifact(self.run_id, filename, artifact):
            return {"error": "save_failed", "detail": "Could not save artifact"}

        self._update_memory(run_memory, iter_memory, artifact, iteration)

        return {
            "artifact": artifact,
            "artifact_path": to_project_relative(config.RUN_STORAGE_PATH / self.run_id / "artifacts" / filename),
        }

    def _post_process_artifact(
        self,
        artifact: dict,
        iter_memory: Optional[dict],
    ) -> dict:
        """Override in subclasses to modify artifact before save. Default: return unchanged."""
        return artifact

    def _update_memory(
        self,
        run_memory: Optional[dict],
        iter_memory: Optional[dict],
        artifact: dict,
        iteration: Optional[int],
    ) -> None:
        """Override in subclasses to update run/iteration memory."""
        pass
