"""Repository graph service - builds knowledge graph from parser artifacts."""

import json
import logging
from pathlib import Path
from typing import Optional

from sqlalchemy.orm import Session

from ..config import config
from ..models.repository import Repository
from ..utils.repo_graph.graph_builder import REQUIRED_ARTIFACTS, build_graph

logger = logging.getLogger(__name__)


def _get_repo_by_id(db: Session, repo_id: str) -> Optional[Repository]:
    """Fetch repository by id."""
    return db.get(Repository, repo_id)


def _artifacts_path_for_repo(repo_id: str) -> Path:
    """Get artifacts directory for a repo."""
    return config.REPO_STORAGE_PATH / repo_id / "artifacts"


def _source_path_for_repo(repo_id: str) -> Path:
    """Get source path for a repo."""
    return config.REPO_STORAGE_PATH / repo_id / "source"


def _check_required_artifacts(artifacts_dir: Path) -> Optional[list[str]]:
    """Check which required artifacts are missing. Returns list of missing names or None if all present."""
    missing = []
    for name in REQUIRED_ARTIFACTS:
        path = artifacts_dir / f"{name}.json"
        if not path.exists():
            missing.append(f"{name}.json")
    return missing if missing else None


def build_repo_graph(repo_id: str, db: Session) -> Optional[dict]:
    """
    Build repository graph from parser artifacts.
    Returns response dict or None on failure.
    Raises no exceptions; returns None for 404/400 cases.
    """
    repo = _get_repo_by_id(db, repo_id)
    if not repo:
        return None

    artifacts_dir = _artifacts_path_for_repo(repo_id)
    if not artifacts_dir.exists():
        return None

    source_path = _source_path_for_repo(repo_id)
    if not source_path.exists():
        return None

    missing = _check_required_artifacts(artifacts_dir)
    if missing:
        return {"error": "missing_artifacts", "missing": missing}

    graph = build_graph(repo_id, artifacts_dir, source_path)
    if graph is None:
        return {"error": "missing_artifacts", "missing": ["one or more required artifacts"]}

    # Save graph
    graph_path = artifacts_dir / "repo_graph.json"
    try:
        graph_path.write_text(json.dumps(graph, indent=2), encoding="utf-8")
    except Exception as e:
        logger.exception("Failed to save repo_graph.json: %s", e)
        return {"error": "save_failed", "detail": str(e)}

    summary = graph.get("summary", {})
    return {
        "repo_id": repo_id,
        "status": "graph_built",
        "graph_path": f"backend/data/repos/{repo_id}/artifacts/repo_graph.json",
        "node_count": summary.get("node_count", 0),
        "edge_count": summary.get("edge_count", 0),
    }


def get_repo_graph(repo_id: str, db: Session) -> Optional[dict]:
    """
    Get saved graph for a repo.
    Returns graph dict or None if not found.
    """
    repo = _get_repo_by_id(db, repo_id)
    if not repo:
        return None

    graph_path = _artifacts_path_for_repo(repo_id) / "repo_graph.json"
    if not graph_path.exists():
        return None

    try:
        data = json.loads(graph_path.read_text(encoding="utf-8"))
        summary = data.get("summary", {})
        return {
            "repo_id": repo_id,
            "graph_path": f"backend/data/repos/{repo_id}/artifacts/repo_graph.json",
            "node_count": summary.get("node_count", 0),
            "edge_count": summary.get("edge_count", 0),
            "graph": data,
        }
    except (OSError, json.JSONDecodeError):
        return None
