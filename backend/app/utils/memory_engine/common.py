"""Common helpers for memory engine."""

import json
import logging
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


def load_json(path: Path) -> Optional[dict]:
    """Load JSON file, return None on failure."""
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        logger.warning("Could not load %s: %s", path, e)
        return None


def save_json(path: Path, data: dict) -> bool:
    """Save dict as JSON. Returns True on success."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return True
    except (OSError, TypeError) as e:
        logger.warning("Could not save %s: %s", path, e)
        return False
