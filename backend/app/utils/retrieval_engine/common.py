"""Common helpers for retrieval engine."""

import json
import logging
import re
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


def load_json(path: Path) -> Optional[Any]:
    """Load JSON file, return None on failure."""
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        logger.warning("Could not load %s: %s", path, e)
        return None


def save_json(path: Path, data: Any) -> bool:
    """Save data as JSON. Returns True on success."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return True
    except (OSError, TypeError) as e:
        logger.warning("Could not save %s: %s", path, e)
        return False


def tokenize(text: str) -> list[str]:
    """Split text into lowercase tokens for scoring."""
    return re.findall(r"\b[a-zA-Z_][a-zA-Z0-9_]*\b", text.lower())
