"""Detect database-related files and usages."""

import logging
from pathlib import Path

from .common import iter_python_files, read_file_safe

logger = logging.getLogger(__name__)

DB_INDICATORS = [
    "Session",
    "sessionmaker",
    "create_engine",
    "get_db",
    "AsyncSession",
    "async_sessionmaker",
]

DB_FILENAMES = ("database.py", "db.py", "session.py", "engine.py")


def _is_db_filename(rel_path: Path) -> bool:
    """Check if filename suggests database."""
    name_lower = rel_path.name.lower()
    return name_lower in DB_FILENAMES


def detect_database(source_path: Path) -> dict:
    """
    Detect database-related files and usages.
    """
    source_path = Path(source_path).resolve()
    files: list[str] = []
    indicators_found: list[str] = []

    for rel_path in iter_python_files(source_path):
        try:
            full_path = source_path / rel_path
            content = read_file_safe(full_path)
            if not content:
                continue

            file_str = str(rel_path).replace("\\", "/")

            for ind in DB_INDICATORS:
                if ind in content:
                    if ind not in indicators_found:
                        indicators_found.append(ind)
                    break

            if _is_db_filename(rel_path):
                if file_str not in files:
                    files.append(file_str)
            else:
                for ind in DB_INDICATORS:
                    if ind in content:
                        if file_str not in files:
                            files.append(file_str)
                        break
        except Exception as e:
            logger.warning("Skipping file %s: %s", rel_path, e)
            continue

    return {
        "files": files,
        "indicators_found": indicators_found,
    }
