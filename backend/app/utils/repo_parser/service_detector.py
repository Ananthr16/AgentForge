"""Detect service layer files and functions."""

import logging
import re
from pathlib import Path

from .common import iter_python_files, read_file_safe

logger = logging.getLogger(__name__)

SERVICE_DIRS = ("services", "service", "usecases", "logic", "use_cases")


def _is_service_dir(rel_path: Path) -> bool:
    """Check if path is under a service-like directory."""
    parts = rel_path.parts
    return any(d in parts for d in SERVICE_DIRS)


def _extract_functions(content: str) -> list[str]:
    """Extract function names from async def or def."""
    return re.findall(r"(?:async\s+)?def\s+(\w+)\s*\(", content)


def detect_services(source_path: Path) -> list[dict]:
    """
    Detect service files in services/, service/, usecases/, logic/
    and return file + functions.
    """
    source_path = Path(source_path).resolve()
    result = []

    for rel_path in iter_python_files(source_path):
        try:
            if not _is_service_dir(rel_path):
                continue

            full_path = source_path / rel_path
            content = read_file_safe(full_path)
            if not content:
                continue

            functions = _extract_functions(content)
            result.append({
                "file": str(rel_path).replace("\\", "/"),
                "functions": functions,
            })
        except Exception as e:
            logger.warning("Skipping file %s: %s", rel_path, e)
            continue

    return result
