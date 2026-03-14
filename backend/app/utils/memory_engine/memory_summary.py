"""Lightweight helpers to generate compact summaries from memory."""

from typing import Any, Optional


def count_routes(memory: Optional[dict]) -> int:
    """Number of routes in route_inventory."""
    if not memory:
        return 0
    gc = memory.get("global_context") or {}
    inv = gc.get("route_inventory") or {}
    routes = inv.get("routes") or []
    return len(routes)


def count_schemas(memory: Optional[dict]) -> int:
    """Number of schemas in schema_inventory."""
    if not memory:
        return 0
    gc = memory.get("global_context") or {}
    inv = gc.get("schema_inventory") or {}
    schemas = inv.get("schemas") or []
    return len(schemas)


def count_services(memory: Optional[dict]) -> int:
    """Number of service entries in service_inventory."""
    if not memory:
        return 0
    gc = memory.get("global_context") or {}
    inv = gc.get("service_inventory") or {}
    services = inv.get("services") or []
    return len(services)


def count_models(memory: Optional[dict]) -> int:
    """Number of models in model_inventory."""
    if not memory:
        return 0
    gc = memory.get("global_context") or {}
    inv = gc.get("model_inventory") or {}
    models = inv.get("models") or []
    return len(models)


def iterations_completed(memory: Optional[dict]) -> int:
    """Number of iterations in run."""
    if not memory:
        return 0
    iters = memory.get("iterations") or []
    return len(iters)


def get_memory_summary(memory: Optional[dict]) -> dict:
    """Get compact summary of run memory."""
    return {
        "routes": count_routes(memory),
        "schemas": count_schemas(memory),
        "services": count_services(memory),
        "models": count_models(memory),
        "iterations_completed": iterations_completed(memory),
    }
