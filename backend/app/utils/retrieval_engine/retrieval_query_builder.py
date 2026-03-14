"""Normalize retrieval queries - extract route, method, stage priorities."""

import re
from typing import Any, Dict, List, Optional


def parse_query(query: str, stage: str = "") -> Dict[str, Any]:
    """
    Parse query into tokens, inferred route, method, and stage priorities.
    Returns dict with: tokens, route, method, stage.
    """
    tokens = _tokenize(query)
    route = _infer_route(query)
    method = _infer_method(query)
    return {
        "tokens": tokens,
        "route": route,
        "method": method,
        "stage": stage or "test_generation",
    }


def _tokenize(text: str) -> List[str]:
    """Extract tokens for scoring."""
    return re.findall(r"\b[a-zA-Z_][a-zA-Z0-9_]*\b", text.lower())


def _infer_route(query: str) -> Optional[str]:
    """Infer route path from query, e.g. 'POST /users' -> /users."""
    # Match /path or /path/with/segments
    m = re.search(r"/(?:[\w\-]+/)*[\w\-]*", query)
    if m:
        path = m.group(0).rstrip("/") or "/"
        return path if path else "/"
    return None


def _infer_method(query: str) -> Optional[str]:
    """Infer HTTP method from query."""
    q = query.upper()
    for m in ("GET", "POST", "PUT", "PATCH", "DELETE"):
        if m in q:
            return m
    return None
