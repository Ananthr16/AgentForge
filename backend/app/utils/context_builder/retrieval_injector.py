"""Inject retrieval results into context bundle."""

from typing import Any, Dict, List, Optional

# Avoid circular import - we call retrieval_service from context_service
# This module only defines the compact format


def to_compact_retrieval_result(result: Dict[str, Any]) -> Dict[str, Any]:
    """Convert full retrieval result to compact format for context bundle."""
    return {
        "chunk_id": result.get("chunk_id", ""),
        "file": result.get("file", ""),
        "type": result.get("type", ""),
        "summary": result.get("summary", ""),
        "source": result.get("source", ""),
    }


def compact_retrieval_results(results: List[Dict[str, Any]], max_results: int) -> List[Dict[str, Any]]:
    """Convert retrieval results to compact format, limited to max_results."""
    return [to_compact_retrieval_result(r) for r in results[:max_results]]
