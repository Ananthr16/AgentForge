"""Retrieval service - index and query at run level."""

import logging
from pathlib import Path
from typing import Any, Optional

from ..config import config, to_project_relative
from ..utils.memory_engine.run_memory_manager import load_run_memory
from ..utils.retrieval_engine.chunker import build_chunks
from ..utils.retrieval_engine.chunk_summary import apply_summaries
from ..utils.retrieval_engine.deterministic_retriever import retrieve_deterministic
from ..utils.retrieval_engine.hybrid_ranker import merge_and_rank
from ..utils.retrieval_engine.index_store import (
    build_index_metadata,
    get_retrieval_dir,
    load_chunk_summaries,
    load_chunks,
    load_retrieval_index,
    save_chunk_summaries,
    save_chunks,
    save_retrieval_index,
)
from ..utils.retrieval_engine.retrieval_query_builder import parse_query
from ..utils.retrieval_engine.semantic_retriever import retrieve_semantic_fallback

logger = logging.getLogger(__name__)

REQUIRED_ARTIFACTS = (
    "route_inventory",
    "schema_inventory",
    "service_inventory",
    "model_inventory",
    "auth_summary",
    "database_summary",
    "repo_graph",
)


def _run_path(run_id: str) -> Path:
    return config.RUN_STORAGE_PATH / run_id


def _resolve_source_root(repo_id: str, global_context: dict) -> Optional[Path]:
    """Resolve repo source path from metadata or default layout."""
    meta = global_context.get("repo_metadata") or {}
    source_path = meta.get("source_path")
    if source_path:
        p = Path(source_path)
        if p.exists():
            return p
    default = config.REPO_STORAGE_PATH / repo_id / "source"
    if default.exists():
        return default
    return None


def _verify_repo_context(global_context: dict) -> Optional[str]:
    """Verify required artifacts exist. Returns error message or None."""
    gc = global_context or {}
    missing = [a for a in REQUIRED_ARTIFACTS if not gc.get(a)]
    if missing:
        return f"Run memory missing required repo artifacts: {', '.join(missing)}. Load repo artifacts first."
    return None


def build_retrieval_index(run_id: str) -> dict:
    """
    Build retrieval artifacts for a run.
    Returns response dict or error dict with 'error' key.
    """
    run_path = _run_path(run_id)
    if not run_path.exists():
        return {"error": "run_not_found", "detail": "Run not found"}

    memory = load_run_memory(run_path)
    if not memory:
        return {"error": "memory_missing", "detail": "Run memory not found"}

    gc = memory.get("global_context") or {}
    err = _verify_repo_context(gc)
    if err:
        return {"error": "artifacts_missing", "detail": err}

    repo_id = memory.get("repo_id")
    if not repo_id:
        return {"error": "no_repo", "detail": "Run has no repo_id"}

    source_root = _resolve_source_root(repo_id, gc)
    if not source_root or not source_root.exists():
        return {"error": "source_missing", "detail": "Repo source path not found"}

    try:
        chunks = build_chunks(gc, source_root)
    except Exception as e:
        logger.exception("Chunk build failed for run %s", run_id)
        return {"error": "chunk_failed", "detail": str(e)}

    if not chunks:
        return {"error": "no_chunks", "detail": "No chunks produced from repository"}

    apply_summaries(chunks)
    summaries = {c["chunk_id"]: c["summary"] for c in chunks}

    retrieval_dir = get_retrieval_dir(run_path)
    retrieval_dir.mkdir(parents=True, exist_ok=True)

    if not save_chunks(run_path, chunks):
        return {"error": "save_failed", "detail": "Failed to save chunks.json"}

    if not save_chunk_summaries(run_path, summaries):
        return {"error": "save_failed", "detail": "Failed to save chunk_summaries.json"}

    index_meta = build_index_metadata(chunks)
    index_meta["run_id"] = run_id
    if not save_retrieval_index(run_path, index_meta):
        return {"error": "save_failed", "detail": "Failed to save retrieval_index.json"}

    return {
        "run_id": run_id,
        "status": "indexed",
        "chunk_count": len(chunks),
        "index_path": to_project_relative(run_path / "retrieval" / "retrieval_index.json"),
    }


def get_retrieval_index_summary(run_id: str) -> Optional[dict]:
    """Get retrieval index summary. Returns None if not found."""
    run_path = _run_path(run_id)
    if not run_path.exists():
        return None

    index = load_retrieval_index(run_path)
    if not index:
        return None

    retrieval_path = run_path / "retrieval"
    return {
        "run_id": run_id,
        "chunk_count": index.get("chunk_count", 0),
        "chunk_types": index.get("chunk_types", {}),
        "index_path": to_project_relative(retrieval_path / "retrieval_index.json"),
        "chunks_path": to_project_relative(retrieval_path / "chunks.json"),
        "summaries_path": to_project_relative(retrieval_path / "chunk_summaries.json"),
    }


def query_retrieval(
    run_id: str,
    query: str,
    stage: str = "test_generation",
    max_results: int = 8,
) -> dict:
    """
    Execute retrieval query.
    Returns response dict or error dict with 'error' key.
    """
    run_path = _run_path(run_id)
    if not run_path.exists():
        return {"error": "run_not_found", "detail": "Run not found"}

    chunks = load_chunks(run_path)
    if not chunks:
        return {"error": "index_missing", "detail": "Retrieval index not found. Build index first."}

    summaries = load_chunk_summaries(run_path)
    if not summaries:
        summaries = {c.get("chunk_id", ""): c.get("summary", "") for c in chunks}

    memory = load_run_memory(run_path)
    if not memory:
        return {"error": "memory_missing", "detail": "Run memory not found"}

    gc = memory.get("global_context") or {}

    parsed = parse_query(query, stage)
    det_results = retrieve_deterministic(
        chunks, summaries, gc, parsed, max_results
    )
    exclude = {r["chunk_id"] for r in det_results}
    sem_results = retrieve_semantic_fallback(
        chunks, summaries, parsed.get("tokens", []), exclude, max_results
    )
    results = merge_and_rank(det_results, sem_results, max_results)

    return {
        "run_id": run_id,
        "query": query,
        "stage": stage,
        "results": results,
    }
