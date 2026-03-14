"""Write generated test files into workspace."""

from pathlib import Path
from typing import List, Optional

from .common import get_workspace_path


def write_tests_to_workspace(run_id: str, tests: List[dict]) -> tuple[int, Optional[str]]:
    """
    Write test files from generated_tests artifact into workspace.
    tests: list of {"file_path": str, "content": str}
    Returns (count_written, error_message).
    """
    if not tests or not isinstance(tests, list):
        return 0, None

    workspace = get_workspace_path(run_id)
    if not workspace.exists():
        return 0, "Workspace does not exist"

    written = 0
    for item in tests:
        if not isinstance(item, dict):
            continue
        fp = item.get("file_path")
        content = item.get("content")
        if not fp or content is None:
            continue
        # Normalize path - avoid path traversal
        fp = str(fp).lstrip("/").replace("\\", "/")
        if ".." in fp or fp.startswith("/"):
            continue
        target = (workspace / fp).resolve()
        try:
            target.relative_to(workspace.resolve())
        except ValueError:
            continue  # Path escapes workspace
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(str(content), encoding="utf-8")
            written += 1
        except OSError:
            pass  # Skip files we cannot write

    return written, None
