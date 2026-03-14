"""Thin wrapper for agent invocation."""

from typing import Any, Dict, Optional

from ...services.agent_service import invoke_agent


def invoke(
    run_id: str,
    agent_name: str,
    iteration: Optional[int] = None,
) -> Dict[str, Any]:
    """Invoke an agent. Returns result dict with artifact or error."""
    return invoke_agent(
        run_id,
        agent_name=agent_name,
        iteration=iteration,
        query=None,
        task_override=None,
        max_retrieval_results=8,
    )
