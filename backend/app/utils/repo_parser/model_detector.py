"""Detect ORM/data models."""

import logging
import re
from pathlib import Path

from .common import iter_python_files, read_file_safe

logger = logging.getLogger(__name__)

# class X(Base): or class X(SQLModel): or class X(DeclarativeBase):
MODEL_PATTERN = re.compile(
    r"class\s+(\w+)\s*\(\s*(Base|SQLModel|DeclarativeBase)\s*\)"
)


def detect_models(source_path: Path) -> list[dict]:
    """
    Detect ORM models: class X(Base):, class X(SQLModel):, class X(DeclarativeBase):
    """
    source_path = Path(source_path).resolve()
    models = []

    for rel_path in iter_python_files(source_path):
        try:
            full_path = source_path / rel_path
            content = read_file_safe(full_path)
            if not content:
                continue

            file_str = str(rel_path).replace("\\", "/")

            for match in MODEL_PATTERN.finditer(content):
                models.append({
                    "name": match.group(1),
                    "file": file_str,
                    "base_class": match.group(2),
                })
        except Exception as e:
            logger.warning("Skipping file %s: %s", rel_path, e)
            continue

    return models
