"""Deterministic retrieval using repo graph and inventories."""

from typing import Any, Optional


def _chunk_matches_route(chunk: dict, route: Optional[str], method: Optional[str]) -> bool:
    """Check if route_handler chunk matches route and method."""
    if chunk.get("type") != "route_handler":
        return False
    linked = chunk.get("linked_entities") or {}
    c_route = linked.get("route")
    c_method = (linked.get("method") or "").upper()
    if route and c_route and _normalize_route(c_route) != _normalize_route(route):
        return False
    if method and c_method and c_method != method.upper():
        return False
    return True


def _normalize_route(r: str) -> str:
    return r.strip("/") or ""


def _chunk_matches_file(chunk: dict, file: str) -> bool:
    return (chunk.get("file") or "") == file


def _get_edges_from(repo_graph: dict, node_id: str) -> list[dict]:
    """Get edges where from=node_id."""
    edges = repo_graph.get("edges") or []
    return [e for e in edges if e.get("from") == node_id]


def _find_route_node_id(repo_graph: dict, route: Optional[str], method: Optional[str]) -> Optional[str]:
    """Find route node id matching route and method."""
    nodes = repo_graph.get("nodes") or []
    norm_route = _normalize_route(route or "")
    for n in nodes:
        if n.get("type") != "route":
            continue
        meta = n.get("metadata") or {}
        n_path = meta.get("path") or ""
        n_method = (meta.get("method") or "").upper()
        if route and _normalize_route(n_path) != norm_route:
            continue
        if method and n_method != method.upper():
            continue
        return n.get("id")
    return None


def _node_id_to_chunk_type(node_type: str) -> str:
    """Map graph node type to chunk type."""
    m = {
        "route": "route_handler",
        "schema": "schema_definition",
        "service": "service_function",
        "model": "model_definition",
        "auth": "auth_dependency",
        "database": "database_setup",
    }
    return m.get(node_type, "")


def _build_chunk_index(chunks: list[dict]) -> dict[str, list[str]]:
    """
    Build index: (type, file, symbol, route, method) -> chunk_ids.
    Returns dict keyed by composite keys for lookup.
    """
    by_id = {c["chunk_id"]: c for c in chunks}
    route_to_chunks: dict[str, list[str]] = {}
    file_to_chunks: dict[str, list[str]] = {}
    type_symbol_to_chunks: dict[str, list[str]] = {}

    for c in chunks:
        cid = c["chunk_id"]
        file = c.get("file") or ""
        ctype = c.get("type") or ""
        symbol = c.get("symbol") or ""
        linked = c.get("linked_entities") or {}

        key_file = f"file:{file}"
        file_to_chunks.setdefault(key_file, []).append(cid)

        key_ts = f"{ctype}:{symbol}"
        type_symbol_to_chunks.setdefault(key_ts, []).append(cid)

        if ctype == "route_handler":
            r = linked.get("route") or ""
            m = (linked.get("method") or "").upper()
            key = f"route:{_normalize_route(r)}:{m}"
            route_to_chunks.setdefault(key, []).append(cid)

    return {
        "by_route": route_to_chunks,
        "by_file": file_to_chunks,
        "by_type_symbol": type_symbol_to_chunks,
    }


def retrieve_deterministic(
    chunks: list[dict],
    chunk_summaries: dict[str, str],
    global_context: dict,
    parsed_query: dict,
    max_results: int,
) -> list[dict]:
    """
    Deterministic retrieval using graph and inventories.
    Returns list of result dicts: chunk_id, file, type, symbol, score, source, summary.
    """
    repo_graph = global_context.get("repo_graph") or {}
    route = parsed_query.get("route")
    method = parsed_query.get("method")
    stage = parsed_query.get("stage") or "test_generation"

    idx = _build_chunk_index(chunks)
    by_id = {c["chunk_id"]: c for c in chunks}
    seen: set[str] = set()
    results: list[dict] = []

    def add_result(cid: str, score: float, source: str = "deterministic"):
        if cid in seen:
            return
        seen.add(cid)
        c = by_id.get(cid)
        if not c:
            return
        results.append({
            "chunk_id": cid,
            "file": c.get("file", ""),
            "type": c.get("type", ""),
            "symbol": c.get("symbol", ""),
            "score": score,
            "source": source,
            "summary": chunk_summaries.get(cid, c.get("summary", "")),
        })

    # 1. Route+method match: route_handler chunks
    if route or method:
        route_key = f"route:{_normalize_route(route or '')}:{(method or '').upper()}"
        for key, cids in sorted(idx["by_route"].items()):
            if route and method and key == route_key:
                for cid in cids:
                    add_result(cid, 1.0)
            elif route and key.startswith(f"route:{_normalize_route(route)}:"):
                for cid in cids:
                    add_result(cid, 0.95)
            elif method and key.endswith(f":{method.upper()}"):
                for cid in cids:
                    add_result(cid, 0.9)

    # 2. Same-file chunks for matched route handlers
    for r in list(results):
        c = by_id.get(r["chunk_id"])
        if not c or c.get("type") != "route_handler":
            continue
        file = c.get("file") or ""
        if not file:
            continue
        key = f"file:{file}"
        for cid in idx["by_file"].get(key, []):
            if cid != r["chunk_id"]:
                add_result(cid, 0.85)

    # 3. Graph-based: follow edges from route node to linked nodes
    route_node_id = _find_route_node_id(repo_graph, route, method)
    if route_node_id:
        edges = _get_edges_from(repo_graph, route_node_id)
        target_ids = sorted(e.get("to") for e in edges if e.get("to"))
        nodes = {n["id"]: n for n in repo_graph.get("nodes") or []}
        for tid in target_ids:
            n = nodes.get(tid)
            if not n:
                continue
            node_type = n.get("type", "")
            chunk_type = _node_id_to_chunk_type(node_type)
            name = n.get("name", "")
            file = n.get("file", "")
            for c in chunks:
                if c.get("type") != chunk_type:
                    continue
                if name and c.get("symbol") == name:
                    add_result(c["chunk_id"], 0.9)
                elif file and c.get("file") == file:
                    add_result(c["chunk_id"], 0.85)

    # 4. Stage-based: for test_generation include auth/database if we have routes
    if stage == "test_generation" and results:
        for c in chunks:
            if c.get("type") in ("auth_dependency", "database_setup"):
                add_result(c["chunk_id"], 0.7)

    # 5. If no route match, prefer route_handler chunks by token overlap (handled by semantic)
    # Deterministic layer returns what we have; semantic fills the rest.

    return results[:max_results]
