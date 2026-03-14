"""Validate generated tests for forbidden AgentForge internal path imports."""

import re
from typing import Any, Dict, List, Optional, Tuple

# Forbidden import prefixes - tests run in workspace, not AgentForge package
FORBIDDEN_IMPORT_PREFIXES = (
    "backend.data.repos",
    "backend.data.runs",
    "backend.app",
)

_FORBIDDEN_PATTERNS = tuple(
    re.compile(re.escape(prefix), re.IGNORECASE) for prefix in FORBIDDEN_IMPORT_PREFIXES
)


def validate_generated_tests(tests: List[dict]) -> Tuple[bool, Optional[Dict[str, Any]]]:
    """
    Validate generated test content for forbidden import prefixes.

    Returns (valid, failure_result).
    - If valid: (True, None)
    - If invalid: (False, {"validation_failed": True, "reason": str, "forbidden_patterns_found": [...], "affected_test_files": [...]})
    """
    if not tests or not isinstance(tests, list):
        return True, None

    forbidden_found: List[str] = []
    affected_files: List[str] = []

    for item in tests:
        if not isinstance(item, dict):
            continue
        content = item.get("content")
        file_path = item.get("file_path") or "unknown"
        if content is None:
            continue
        content = str(content)
        for i, pat in enumerate(_FORBIDDEN_PATTERNS):
            if pat.search(content):
                prefix = FORBIDDEN_IMPORT_PREFIXES[i]
                if prefix not in forbidden_found:
                    forbidden_found.append(prefix)
                if file_path not in affected_files:
                    affected_files.append(file_path)

    if not forbidden_found:
        return True, None

    return False, {
        "validation_failed": True,
        "reason": "Generated tests contain forbidden imports. Tests run inside the workspace and cannot import from AgentForge internal paths (backend.data.repos, backend.data.runs, backend.app). Use only repository-local imports.",
        "forbidden_patterns_found": forbidden_found,
        "affected_test_files": affected_files,
    }
