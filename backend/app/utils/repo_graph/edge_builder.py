"""Build graph edges from nodes and artifacts."""

from typing import Any

from .link_inference import infer_all_edges


def build_edges(
    nodes: list[dict],
    artifacts: dict[str, Any],
    source_path: Any,
) -> list[dict]:
    """
    Build edges using deterministic heuristics.
    Deduplicates edges by (from, to, relation).
    """
    edges = infer_all_edges(nodes, artifacts, source_path)

    # Deduplicate
    seen = set()
    unique = []
    for e in edges:
        key = (e["from"], e["to"], e["relation"])
        if key not in seen:
            seen.add(key)
            unique.append(e)

    return unique
