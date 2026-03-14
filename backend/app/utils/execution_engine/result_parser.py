"""Parse pytest output into structured execution results."""

import re
from typing import Any, Dict, Optional


def _parse_summary_line(text: str) -> Dict[str, int]:
    """Extract pass/fail/error/skip counts from pytest output."""
    result = {"tests_passed": 0, "tests_failed": 0, "tests_errors": 0, "tests_skipped": 0}
    # Match "X passed", "Y failed", "Z error", "W skipped" in any order
    for pattern, key in [
        (r"(\d+)\s+passed", "tests_passed"),
        (r"(\d+)\s+failed", "tests_failed"),
        (r"(\d+)\s+error", "tests_errors"),
        (r"(\d+)\s+skipped", "tests_skipped"),
    ]:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            result[key] = int(m.group(1))
    return result


def _extract_summary_line(stdout: str, stderr: str) -> str:
    """Find the summary line (e.g. '5 passed, 2 failed in 0.42s')."""
    combined = stdout + "\n" + stderr
    # Look for common patterns
    m = re.search(r"(\d+\s+passed[^=]*?)(?:in\s+[\d.]+s)?", combined, re.IGNORECASE | re.DOTALL)
    if m:
        return m.group(1).strip()
    m = re.search(r"(\d+\s+failed[^=]*?)(?:in\s+[\d.]+s)?", combined, re.IGNORECASE | re.DOTALL)
    if m:
        return m.group(1).strip()
    # Fallback: last line that looks like a summary
    lines = combined.strip().split("\n")
    for line in reversed(lines):
        if re.search(r"\d+\s+(passed|failed|error)", line, re.IGNORECASE):
            return line.strip()
    return ""


def parse_pytest_output(
    stdout: str,
    stderr: str,
    exit_code: int,
    run_id: str,
    iteration: int,
    workspace_path: str,
    dependency_install: Optional[dict] = None,
) -> dict:
    """
    Parse pytest stdout/stderr into structured execution_results.json.
    """
    summary_line = _extract_summary_line(stdout, stderr)
    counts = _parse_summary_line(stdout + "\n" + stderr)
    if not summary_line and (counts["tests_passed"] or counts["tests_failed"] or counts["tests_errors"]):
        summary_line = f"{counts['tests_passed']} passed, {counts['tests_failed']} failed, {counts['tests_errors']} error"

    dep = dependency_install or {
        "attempted": False,
        "succeeded": False,
        "message": "Skipped",
    }

    return {
        "run_id": run_id,
        "iteration": iteration,
        "status": "executed",
        "pytest_exit_code": exit_code,
        "tests_passed": counts["tests_passed"],
        "tests_failed": counts["tests_failed"],
        "tests_errors": counts["tests_errors"],
        "tests_skipped": counts["tests_skipped"],
        "summary_line": summary_line or "unknown",
        "dependency_install": dep,
        "workspace_path": workspace_path,
    }
