"""Detect Pydantic schemas."""

import logging
import re
from pathlib import Path

from .common import iter_python_files, read_file_safe

logger = logging.getLogger(__name__)

# class X(BaseModel): or class X(SQLModel):
SCHEMA_PATTERN = re.compile(
    r"class\s+(\w+)\s*\(\s*(BaseModel|SQLModel)\s*\)"
)


def detect_schemas(source_path: Path) -> list[dict]:
    """
    Detect Pydantic schemas: class X(BaseModel): or class X(SQLModel):
    """
    source_path = Path(source_path).resolve()
    schemas = []

    for rel_path in iter_python_files(source_path):
        try:
            full_path = source_path / rel_path
            content = read_file_safe(full_path)
            if not content:
                continue

            file_str = str(rel_path).replace("\\", "/")

            for match in SCHEMA_PATTERN.finditer(content):
                schemas.append({
                    "name": match.group(1),
                    "file": file_str,
                    "base_class": match.group(2),
                })
        except Exception as e:
            logger.warning("Skipping file %s: %s", rel_path, e)
            continue

    return schemas
