"""Deterministic heuristic inference for graph edges."""

import logging
import re
from pathlib import Path
from typing import Any

from .common import read_file_content

logger = logging.getLogger(__name__)


def _infer_route_schema_edges(
    route_nodes: list[dict],
    schema_nodes: list[dict],
    source_path: Path,
) -> list[dict]:
    """Infer route -> schema (uses_schema) edges from file content."""
    edges = []
    schema_names = {s["name"] for s in schema_nodes}
    if not schema_names:
        return edges

    for route in route_nodes:
        route_id = route["id"]
        file_str = route.get("file", "")
        if not file_str:
            continue
        content = read_file_content(source_path, file_str)
        if not content:
            continue

        for name in schema_names:
            # Look for schema usage: UserCreate, response_model=UserRead, user: UserCreate
            if re.search(rf"\b{re.escape(name)}\b", content):
                schema_id = f"schema:{name}"
                edges.append({
                    "from": route_id,
                    "to": schema_id,
                    "relation": "uses_schema",
                    "confidence": "heuristic",
                })
    return edges


def _infer_route_service_edges(
    route_nodes: list[dict],
    service_nodes: list[dict],
    source_path: Path,
) -> list[dict]:
    """Infer route -> service (calls_service) edges from file content."""
    edges = []
    service_funcs = {s["name"] for s in service_nodes}
    if not service_funcs:
        return edges

    for route in route_nodes:
        route_id = route["id"]
        file_str = route.get("file", "")
        if not file_str:
            continue
        content = read_file_content(source_path, file_str)
        if not content:
            continue

        for fn in service_funcs:
            # Look for service.func(...) or func(...) patterns
            if re.search(rf"\b{re.escape(fn)}\s*\(", content):
                # Find matching service node
                for svc in service_nodes:
                    if svc["name"] == fn:
                        edges.append({
                            "from": route_id,
                            "to": svc["id"],
                            "relation": "calls_service",
                            "confidence": "heuristic",
                        })
                        break
    return edges


def _infer_service_model_edges(
    service_nodes: list[dict],
    model_nodes: list[dict],
    source_path: Path,
) -> list[dict]:
    """Infer service -> model (uses_model) edges from file content."""
    edges = []
    model_names = {m["name"] for m in model_nodes}
    if not model_names:
        return edges

    for svc in service_nodes:
        svc_id = svc["id"]
        file_str = svc.get("file", "")
        if not file_str:
            continue
        content = read_file_content(source_path, file_str)
        if not content:
            continue

        for name in model_names:
            if re.search(rf"\b{re.escape(name)}\b", content):
                model_id = f"model:{name}"
                edges.append({
                    "from": svc_id,
                    "to": model_id,
                    "relation": "uses_model",
                    "confidence": "heuristic",
                })
    return edges


def _infer_route_auth_edges(
    route_nodes: list[dict],
    auth_nodes: list[dict],
    auth_indicators: list[str],
    source_path: Path,
) -> list[dict]:
    """Infer route -> auth (uses_auth) edges from file content."""
    edges = []
    if not auth_nodes and not auth_indicators:
        return edges

    for route in route_nodes:
        route_id = route["id"]
        file_str = route.get("file", "")
        if not file_str:
            continue
        content = read_file_content(source_path, file_str)
        if not content:
            continue

        has_auth = False
        for ind in auth_indicators:
            if ind in content:
                has_auth = True
                break

        if has_auth and auth_nodes:
            for auth in auth_nodes:
                # Link to auth node if route file matches auth file or any auth
                if auth.get("file") == file_str or not auth.get("file"):
                    edges.append({
                        "from": route_id,
                        "to": auth["id"],
                        "relation": "uses_auth",
                        "confidence": "heuristic",
                    })
                    break
            else:
                # Link to first auth node if indicators found
                edges.append({
                    "from": route_id,
                    "to": auth_nodes[0]["id"],
                    "relation": "uses_auth",
                    "confidence": "heuristic",
                })
    return edges


def _infer_service_database_edges(
    service_nodes: list[dict],
    database_nodes: list[dict],
    db_indicators: list[str],
    source_path: Path,
) -> list[dict]:
    """Infer service -> database (uses_database) edges from file content."""
    edges = []
    if not database_nodes and not db_indicators:
        return edges

    for svc in service_nodes:
        svc_id = svc["id"]
        file_str = svc.get("file", "")
        if not file_str:
            continue
        content = read_file_content(source_path, file_str)
        if not content:
            continue

        has_db = False
        for ind in db_indicators:
            if ind in content:
                has_db = True
                break

        if has_db and database_nodes:
            for db in database_nodes:
                if db.get("file") == file_str or not db.get("file"):
                    edges.append({
                        "from": svc_id,
                        "to": db["id"],
                        "relation": "uses_database",
                        "confidence": "heuristic",
                    })
                    break
            else:
                edges.append({
                    "from": svc_id,
                    "to": database_nodes[0]["id"],
                    "relation": "uses_database",
                    "confidence": "heuristic",
                })
    return edges


def infer_all_edges(
    nodes: list[dict],
    artifacts: dict[str, Any],
    source_path: Path,
) -> list[dict]:
    """Infer all edges using deterministic heuristics."""
    edges = []
    route_nodes = [n for n in nodes if n["type"] == "route"]
    schema_nodes = [n for n in nodes if n["type"] == "schema"]
    service_nodes = [n for n in nodes if n["type"] == "service"]
    model_nodes = [n for n in nodes if n["type"] == "model"]
    auth_nodes = [n for n in nodes if n["type"] == "auth"]
    database_nodes = [n for n in nodes if n["type"] == "database"]

    auth_summary = artifacts.get("auth_summary", {})
    auth_indicators = auth_summary.get("indicators_found", [])

    database_summary = artifacts.get("database_summary", {})
    db_indicators = database_summary.get("indicators_found", [])

    try:
        edges.extend(_infer_route_schema_edges(route_nodes, schema_nodes, source_path))
    except Exception as e:
        logger.warning("Route->schema inference failed: %s", e)
    try:
        edges.extend(_infer_route_service_edges(route_nodes, service_nodes, source_path))
    except Exception as e:
        logger.warning("Route->service inference failed: %s", e)
    try:
        edges.extend(_infer_service_model_edges(service_nodes, model_nodes, source_path))
    except Exception as e:
        logger.warning("Service->model inference failed: %s", e)
    try:
        edges.extend(_infer_route_auth_edges(route_nodes, auth_nodes, auth_indicators, source_path))
    except Exception as e:
        logger.warning("Route->auth inference failed: %s", e)
    try:
        edges.extend(_infer_service_database_edges(
            service_nodes, database_nodes, db_indicators, source_path
        ))
    except Exception as e:
        logger.warning("Service->database inference failed: %s", e)

    return edges
