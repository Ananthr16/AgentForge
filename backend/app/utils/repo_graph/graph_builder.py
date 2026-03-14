"""Orchestrate graph construction from parser artifacts."""

from pathlib import Path
from typing import Any, Optional

from .common import load_artifact
from .edge_builder import build_edges
from .node_builder import build_all_nodes

REQUIRED_ARTIFACTS = [
    "repo_structure",
    "route_inventory",
    "schema_inventory",
    "service_inventory",
    "model_inventory",
    "auth_summary",
    "database_summary",
]


def build_graph(
    repo_id: str,
    artifacts_dir: Path,
    source_path: Path,
) -> Optional[dict]:
    """
    Build repository graph from parser artifacts.
    Returns graph dict or None if required artifacts missing.
    """
    artifacts_dir = Path(artifacts_dir)
    source_path = Path(source_path)

    # Load required artifacts
    artifacts = {}
    for name in REQUIRED_ARTIFACTS:
        data = load_artifact(artifacts_dir, name)
        if data is None:
            return None
        artifacts[name] = data

    # Build nodes
    nodes = build_all_nodes(artifacts)

    # Build edges
    edges = build_edges(nodes, artifacts, source_path)

    # Sort for deterministic output
    nodes = sorted(nodes, key=lambda n: n["id"])
    edges = sorted(edges, key=lambda e: (e["from"], e["to"], e["relation"]))

    # Build summary
    node_types = {}
    for n in nodes:
        t = n["type"]
        node_types[t] = node_types.get(t, 0) + 1

    return {
        "repo_id": repo_id,
        "nodes": nodes,
        "edges": edges,
        "summary": {
            "node_count": len(nodes),
            "edge_count": len(edges),
            "node_types": node_types,
        },
    }
