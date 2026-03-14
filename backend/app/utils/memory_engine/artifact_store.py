"""Load repo artifacts into run memory."""

from pathlib import Path
from typing import Any, Optional

from .common import load_json

ARTIFACT_MAPPING = {
    "repo_structure.json": "repo_structure",
    "dependency_summary.json": "dependency_summary",
    "route_inventory.json": "route_inventory",
    "schema_inventory.json": "schema_inventory",
    "service_inventory.json": "service_inventory",
    "model_inventory.json": "model_inventory",
    "auth_summary.json": "auth_summary",
    "database_summary.json": "database_summary",
    "repo_graph.json": "repo_graph",
}


def load_repo_artifacts(repo_artifacts_path: Path) -> dict[str, Any]:
    """
    Load all available repo artifacts.
    Returns dict mapping global_context key -> loaded data.
    Skips missing artifacts.
    """
    result = {}
    for filename, key in ARTIFACT_MAPPING.items():
        path = repo_artifacts_path / filename
        data = load_json(path)
        if data is not None:
            result[key] = data
    return result


def load_repo_metadata(repo_path: Path) -> dict:
    """Load repo metadata from metadata.json."""
    path = repo_path / "metadata.json"
    data = load_json(path)
    return data if data else {}
