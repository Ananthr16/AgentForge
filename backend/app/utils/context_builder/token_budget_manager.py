"""Deterministic size-control for context bundles."""

from typing import Any, Dict, List

MAX_MEMORY_INVENTORY_ITEMS = 20
MAX_ITERATION_ITEMS = 10
MAX_ITERATION_STR_LEN = 500


def trim_memory_summary(memory_summary: Dict[str, Any]) -> Dict[str, Any]:
    """Trim memory summary inventories if too large. Keys processed in sorted order."""
    result = dict(memory_summary)
    gc = result.get("global_context") or {}
    trimmed_gc = {}
    for key in sorted(gc.keys()):
        items = gc[key]
        if isinstance(items, list):
            trimmed_gc[key] = items[:MAX_MEMORY_INVENTORY_ITEMS]
        else:
            trimmed_gc[key] = items
    result["global_context"] = trimmed_gc
    return result


def trim_iteration_context(iter_ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Trim iteration context fields. Applied last."""
    result = dict(iter_ctx)
    for key in ("strategy_summary", "failure_analysis", "refinement_decision"):
        if key in result and result[key] is not None:
            val = result[key]
            if isinstance(val, str) and len(val) > MAX_ITERATION_STR_LEN:
                result[key] = val[: MAX_ITERATION_STR_LEN - 3] + "..."
    for key in ("execution_results", "coverage_gaps", "generated_tests"):
        if key in result and isinstance(result[key], list):
            result[key] = result[key][:MAX_ITERATION_ITEMS]
    return result


def apply_budget(bundle: Dict[str, Any]) -> Dict[str, Any]:
    """
    Apply token-budget style limits to bundle.
    Keeps role, constraints, task, output_format always.
    Trims memory_summary and iteration_context.
    """
    result = dict(bundle)
    if "memory_summary" in result and result["memory_summary"]:
        result["memory_summary"] = trim_memory_summary(result["memory_summary"])
    if "iteration_context" in result and result["iteration_context"]:
        result["iteration_context"] = trim_iteration_context(result["iteration_context"])
    return result
