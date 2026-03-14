"""Build compact memory summary from run memory."""

from typing import Any, Dict, Optional

from ...utils.memory_engine.memory_summary import get_memory_summary

MAX_INVENTORY_ITEMS = 20
MAX_ITEM_STR_LEN = 200


def _truncate_list(items: list, max_items: int) -> list:
    """Keep first max_items, deterministically."""
    return items[:max_items]


def _truncate_str(s: str, max_len: int) -> str:
    """Truncate string with ellipsis."""
    if len(s) <= max_len:
        return s
    return s[: max_len - 3] + "..."


def _compact_inventory(inv: Optional[dict], key: str, max_items: int = MAX_INVENTORY_ITEMS) -> list:
    """Produce compact list from inventory."""
    if not inv:
        return []
    items = inv.get(key) or []
    out = []
    for i, item in enumerate(_truncate_list(items, max_items)):
        if isinstance(item, dict):
            keys = sorted(item.keys())[:8]
            compact = {k: _truncate_str(str(item[k]), MAX_ITEM_STR_LEN) for k in keys}
            out.append(compact)
        else:
            out.append(_truncate_str(str(item), MAX_ITEM_STR_LEN))
    return out


def build_memory_summary(run_memory: Optional[dict]) -> Dict[str, Any]:
    """
    Build compact memory summary from run memory.
    Includes repo_metadata, counts, auth/db presence, compact inventories.
    """
    if not run_memory:
        return {
            "repo_metadata": {},
            "counts": {"routes": 0, "schemas": 0, "services": 0, "models": 0},
            "has_auth": False,
            "has_database": False,
            "has_repo_graph": False,
            "global_context": {},
        }

    gc = run_memory.get("global_context") or {}
    counts = get_memory_summary(run_memory)

    auth = gc.get("auth_summary") or {}
    db = gc.get("database_summary") or {}
    repo_graph = gc.get("repo_graph") or {}

    has_auth = bool(auth.get("files") or auth.get("indicators_found"))
    has_database = bool(db.get("files") or db.get("indicators_found"))
    has_repo_graph = bool(repo_graph.get("nodes") or repo_graph.get("edges"))

    compact_global = {
        "route_inventory": _compact_inventory(gc.get("route_inventory"), "routes"),
        "schema_inventory": _compact_inventory(gc.get("schema_inventory"), "schemas"),
        "service_inventory": _compact_inventory(gc.get("service_inventory"), "services"),
        "model_inventory": _compact_inventory(gc.get("model_inventory"), "models"),
    }

    repo_metadata = gc.get("repo_metadata") or {}
    if isinstance(repo_metadata, dict):
        keys = sorted(repo_metadata.keys())[:12]
        repo_metadata = {k: _truncate_str(str(repo_metadata[k]), MAX_ITEM_STR_LEN) for k in keys}

    return {
        "repo_metadata": repo_metadata,
        "counts": counts,
        "has_auth": has_auth,
        "has_database": has_database,
        "has_repo_graph": has_repo_graph,
        "global_context": compact_global,
    }
