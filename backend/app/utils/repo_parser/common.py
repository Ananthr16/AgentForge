"""Common helpers for repo parser."""

import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


def read_file_safe(path: Path, encoding: str = "utf-8") -> Optional[str]:
    """Read file content, return None on failure."""
    try:
        return path.read_text(encoding=encoding, errors="ignore")
    except (OSError, UnicodeDecodeError) as e:
        logger.warning("Could not read %s: %s", path, e)
        return None


def iter_python_files(source_path: Path) -> list[Path]:
    """Yield all .py files under source_path, relative paths for display."""
    source_path = Path(source_path).resolve()
    if not source_path.exists():
        return []
    result = []
    for p in source_path.rglob("*.py"):
        if p.is_file():
            try:
                rel = p.relative_to(source_path)
                result.append(rel)
            except ValueError:
                continue
    return sorted(result, key=lambda x: str(x))
