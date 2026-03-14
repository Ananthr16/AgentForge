"""Detect FastAPI entrypoints."""

import logging
from pathlib import Path

from .common import iter_python_files, read_file_safe

logger = logging.getLogger(__name__)


def detect_fastapi_entrypoints(source_path: Path) -> list[dict]:
    """
    Detect likely FastAPI app entry files.
    Look for: FastAPI(, app = FastAPI(, include_router(
    """
    source_path = Path(source_path).resolve()
    entrypoints = []

    for rel_path in iter_python_files(source_path):
        try:
            full_path = source_path / rel_path
            content = read_file_safe(full_path)
            if not content:
                continue

            has_fastapi = "FastAPI(" in content or "app = FastAPI(" in content
            has_include_router = "include_router(" in content

            if has_fastapi or has_include_router:
                entrypoints.append({
                    "file": str(rel_path).replace("\\", "/"),
                    "has_fastapi_init": has_fastapi,
                    "has_include_router": has_include_router,
                })
        except Exception as e:
            logger.warning("Skipping file %s: %s", rel_path, e)
            continue

    return entrypoints
