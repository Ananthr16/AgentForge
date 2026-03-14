"""Build graph nodes from parser artifacts."""

import re
from pathlib import Path
from typing import Any


def _sanitize_id_part(s: str) -> str:
    """Sanitize string for use in node id. Deterministic output."""
    if not s:
        return "unknown"
    s = str(s).strip()
    # For paths: / -> root, /users -> users
    if s == "/" or s == "":
        return "root"
    cleaned = s.strip("/").replace("/", "_")
    cleaned = re.sub(r"[^a-zA-Z0-9_-]", "_", cleaned)
    return cleaned if cleaned else "root"


def build_route_nodes(route_inventory: dict) -> list[dict]:
    """Build route nodes from route_inventory.json."""
    nodes = []
    routes = route_inventory.get("routes", [])
    for r in routes:
        method = r.get("method", "GET")
        path = r.get("path", "/")
        handler = r.get("handler", "unknown")
        file_str = r.get("file", "")
        node_id = f"route:{method}:{_sanitize_id_part(path)}:{_sanitize_id_part(handler)}"
        nodes.append({
            "id": node_id,
            "type": "route",
            "name": handler,
            "file": file_str,
            "metadata": {
                "path": path,
                "method": method,
                "router_type": r.get("router_type", "app"),
            },
        })
    return nodes


def build_schema_nodes(schema_inventory: dict) -> list[dict]:
    """Build schema nodes from schema_inventory.json."""
    nodes = []
    schemas = schema_inventory.get("schemas", [])
    for s in schemas:
        name = s.get("name", "unknown")
        node_id = f"schema:{name}"
        nodes.append({
            "id": node_id,
            "type": "schema",
            "name": name,
            "file": s.get("file", ""),
            "metadata": {"base_class": s.get("base_class", "BaseModel")},
        })
    return nodes


def build_service_nodes(service_inventory: dict) -> list[dict]:
    """Build service nodes from service_inventory.json."""
    nodes = []
    services = service_inventory.get("services", [])
    for svc in services:
        file_str = svc.get("file", "")
        functions = svc.get("functions", [])
        if functions:
            for fn in functions:
                node_id = f"service:{_sanitize_id_part(file_str)}:{fn}"
                nodes.append({
                    "id": node_id,
                    "type": "service",
                    "name": fn,
                    "file": file_str,
                    "metadata": {"function": fn},
                })
        else:
            node_id = f"service:{_sanitize_id_part(file_str)}:file"
            nodes.append({
                "id": node_id,
                "type": "service",
                "name": Path(file_str).stem if file_str else "unknown",
                "file": file_str,
                "metadata": {},
            })
    return nodes


def build_model_nodes(model_inventory: dict) -> list[dict]:
    """Build model nodes from model_inventory.json."""
    nodes = []
    models = model_inventory.get("models", [])
    for m in models:
        name = m.get("name", "unknown")
        node_id = f"model:{name}"
        nodes.append({
            "id": node_id,
            "type": "model",
            "name": name,
            "file": m.get("file", ""),
            "metadata": {"base_class": m.get("base_class", "Base")},
        })
    return nodes


def build_auth_nodes(auth_summary: dict) -> list[dict]:
    """Build auth nodes from auth_summary.json."""
    nodes = []
    files = auth_summary.get("files", [])
    indicators = auth_summary.get("indicators_found", [])
    if files:
        for f in files:
            node_id = f"auth:{_sanitize_id_part(f)}"
            nodes.append({
                "id": node_id,
                "type": "auth",
                "name": Path(f).stem if f else "auth",
                "file": f,
                "metadata": {"indicators": indicators},
            })
    elif indicators:
        node_id = "auth:indicators"
        nodes.append({
            "id": node_id,
            "type": "auth",
            "name": "auth",
            "file": "",
            "metadata": {"indicators": indicators},
        })
    return nodes


def build_database_nodes(database_summary: dict) -> list[dict]:
    """Build database nodes from database_summary.json."""
    nodes = []
    files = database_summary.get("files", [])
    indicators = database_summary.get("indicators_found", [])
    if files:
        for f in files:
            node_id = f"database:{_sanitize_id_part(f)}"
            nodes.append({
                "id": node_id,
                "type": "database",
                "name": Path(f).stem if f else "database",
                "file": f,
                "metadata": {"indicators": indicators},
            })
    elif indicators:
        node_id = "database:indicators"
        nodes.append({
            "id": node_id,
            "type": "database",
            "name": "database",
            "file": "",
            "metadata": {"indicators": indicators},
        })
    return nodes


def build_all_nodes(artifacts: dict[str, Any]) -> list[dict]:
    """Build all nodes from loaded artifacts."""
    nodes = []
    nodes.extend(build_route_nodes(artifacts.get("route_inventory", {"routes": []})))
    nodes.extend(build_schema_nodes(artifacts.get("schema_inventory", {"schemas": []})))
    nodes.extend(build_service_nodes(artifacts.get("service_inventory", {"services": []})))
    nodes.extend(build_model_nodes(artifacts.get("model_inventory", {"models": []})))
    nodes.extend(build_auth_nodes(artifacts.get("auth_summary", {"files": [], "indicators_found": []})))
    nodes.extend(build_database_nodes(artifacts.get("database_summary", {"files": [], "indicators_found": []})))
    return nodes
