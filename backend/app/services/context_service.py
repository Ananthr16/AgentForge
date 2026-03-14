"""Context service - build and manage context bundles."""

import logging
import re
from pathlib import Path
from typing import Any, List, Optional

from ..config import config, to_project_relative
from ..utils.context_builder.context_bundle_builder import build_context_bundle
from ..utils.context_builder.prompt_templates import is_supported_agent
from ..utils.memory_engine.iteration_memory_manager import load_iteration_memory
from ..utils.memory_engine.run_memory_manager import load_run_memory
from .retrieval_service import query_retrieval

logger = logging.getLogger(__name__)


def _run_path(run_id: str) -> Path:
    return config.RUN_STORAGE_PATH / run_id


def _context_dir(run_id: str) -> Path:
    return _run_path(run_id) / "context"


def _next_context_number(context_dir: Path, agent_name: str) -> int:
    """Get next deterministic number for context file."""
    context_dir.mkdir(parents=True, exist_ok=True)
    pattern = re.compile(rf"context_{re.escape(agent_name)}_(\d+)\.json")
    max_num = 0
    for f in context_dir.iterdir():
        if f.is_file():
            m = pattern.match(f.name)
            if m:
                max_num = max(max_num, int(m.group(1)))
    return max_num + 1


def _save_context_bundle(
    run_id: str,
    agent_name: str,
    bundle: dict,
) -> Optional[str]:
    """Save bundle to context dir. Returns project-relative path or None."""
    ctx_dir = _context_dir(run_id)
    num = _next_context_number(ctx_dir, agent_name)
    filename = f"context_{agent_name}_{num:03d}.json"
    path = ctx_dir / filename
    from ..utils.context_builder.common import save_json

    if not save_json(path, bundle):
        return None
    return to_project_relative(config.RUN_STORAGE_PATH / run_id / "context" / filename)


def build_and_save_context(
    run_id: str,
    agent_name: str,
    task: Optional[str] = None,
    stage: str = "test_generation",
    iteration: Optional[int] = None,
    query: Optional[str] = None,
    max_retrieval_results: int = 8,
) -> dict:
    """
    Build context bundle and save it.
    Returns response dict or error dict with 'error' key.
    """
    run_path = _run_path(run_id)
    if not run_path.exists():
        return {"error": "run_not_found", "detail": "Run not found"}

    if not is_supported_agent(agent_name):
        return {"error": "unsupported_agent", "detail": f"Unsupported agent: {agent_name}"}

    run_memory = load_run_memory(run_path)
    if not run_memory:
        return {"error": "memory_missing", "detail": "Run memory not found"}

    iter_memory = None
    if iteration is not None:
        if iteration < 1:
            return {"error": "invalid_iteration", "detail": "Iteration must be >= 1"}
        iter_memory = load_iteration_memory(run_path, iteration)
        if not iter_memory:
            return {"error": "iteration_not_found", "detail": "Iteration not found"}

    retrieval_results: List[dict] = []
    if query:
        ret_result = query_retrieval(
            run_id,
            query=query,
            stage=stage,
            max_results=max_retrieval_results,
        )
        if "error" in ret_result:
            return {"error": "retrieval_failed", "detail": ret_result.get("detail", "Retrieval failed")}
        retrieval_results = ret_result.get("results") or []

    bundle = build_context_bundle(
        run_id=run_id,
        agent_name=agent_name,
        stage=stage,
        iteration=iteration,
        run_memory=run_memory,
        iter_memory=iter_memory,
        retrieval_results=retrieval_results,
        task=task,
        max_retrieval_results=max_retrieval_results,
    )

    context_path = _save_context_bundle(run_id, agent_name, bundle)
    if not context_path:
        return {"error": "save_failed", "detail": "Failed to save context bundle"}

    return {
        "run_id": run_id,
        "agent_name": agent_name,
        "stage": stage,
        "context_path": context_path,
        "sections": bundle.get("sections", []),
    }


def list_context_bundles(run_id: str) -> Optional[List[dict]]:
    """List saved context bundles for a run. Returns None if run not found."""
    run_path = _run_path(run_id)
    if not run_path.exists():
        return None

    ctx_dir = _context_dir(run_id)
    if not ctx_dir.exists():
        return []

    bundles = []
    for f in sorted(ctx_dir.glob("context_*.json")):
        if f.is_file():
            bundles.append({
                "filename": f.name,
                "path": to_project_relative(ctx_dir / f.name),
            })
    return bundles


def get_context_bundle(run_id: str, context_file: str) -> Optional[dict]:
    """Load a specific context bundle. Returns None if not found."""
    if ".." in context_file or "/" in context_file or "\\" in context_file:
        return None
    run_path = _run_path(run_id)
    if not run_path.exists():
        return None

    ctx_dir = _context_dir(run_id)
    path = ctx_dir / context_file
    if not path.exists() or not path.is_file():
        return None

    if not context_file.endswith(".json"):
        return None

    from ..utils.context_builder.common import load_json

    return load_json(path)
