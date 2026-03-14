"""Save and load retrieval artifacts."""

import logging
from pathlib import Path
from typing import Any, Optional

from .common import load_json, save_json

logger = logging.getLogger(__name__)


def get_retrieval_dir(run_path: Path) -> Path:
    """Get retrieval subdirectory for a run."""
    return run_path / "retrieval"


def save_chunks(run_path: Path, chunks: list[dict]) -> bool:
    """Save chunks.json."""
    path = get_retrieval_dir(run_path) / "chunks.json"
    return save_json(path, chunks)


def load_chunks(run_path: Path) -> Optional[list[dict]]:
    """Load chunks.json."""
    path = get_retrieval_dir(run_path) / "chunks.json"
    data = load_json(path)
    return data if isinstance(data, list) else None


def save_chunk_summaries(run_path: Path, summaries: dict[str, str]) -> bool:
    """Save chunk_summaries.json."""
    path = get_retrieval_dir(run_path) / "chunk_summaries.json"
    return save_json(path, summaries)


def load_chunk_summaries(run_path: Path) -> Optional[dict[str, str]]:
    """Load chunk_summaries.json."""
    path = get_retrieval_dir(run_path) / "chunk_summaries.json"
    data = load_json(path)
    return data if isinstance(data, dict) else None


def save_retrieval_index(run_path: Path, index: dict) -> bool:
    """Save retrieval_index.json."""
    path = get_retrieval_dir(run_path) / "retrieval_index.json"
    return save_json(path, index)


def load_retrieval_index(run_path: Path) -> Optional[dict]:
    """Load retrieval_index.json."""
    path = get_retrieval_dir(run_path) / "retrieval_index.json"
    return load_json(path)


def build_index_metadata(chunks: list[dict]) -> dict:
    """Build retrieval_index content from chunks."""
    chunk_types: dict[str, int] = {}
    for c in chunks:
        t = c.get("type") or "unknown"
        chunk_types[t] = chunk_types.get(t, 0) + 1
    return {
        "chunk_count": len(chunks),
        "chunk_types": dict(sorted(chunk_types.items())),
    }
