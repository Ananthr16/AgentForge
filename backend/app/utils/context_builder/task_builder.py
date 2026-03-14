"""Build task section for context bundle."""

from typing import Optional

from .prompt_templates import get_default_task


def build_task_section(
    task: Optional[str],
    agent_name: str,
) -> dict:
    """Build task section. Uses provided task or default from template."""
    text = (task or "").strip() or get_default_task(agent_name)
    return {"text": text}
