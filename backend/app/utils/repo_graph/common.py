"""Common helpers for repo graph."""

import json
import logging
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


def load_artifact(artifacts_dir: Path, name: str) -> Optional[dict[str, Any]]:
    """Load a JSON artifact, return None on failure."""
    path = artifacts_dir / f"{name}.json"
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        logger.warning("Could not load %s: %s", path, e)
        return None


def read_file_content(source_path: Path, rel_file: str) -> Optional[str]:
    """Read file content from source path."""
    try:
        full = source_path / rel_file
        return full.read_text(encoding="utf-8", errors="ignore")
    except (OSError, UnicodeDecodeError):
        return None
