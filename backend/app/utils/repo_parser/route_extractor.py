"""Extract FastAPI routes from decorators."""

import logging
import re
from pathlib import Path

from .common import iter_python_files, read_file_safe

logger = logging.getLogger(__name__)

# Pattern: @app.get("/path") or @router.post("/path") or @router.get("/path", ...)
ROUTE_PATTERN = re.compile(
    r"@(app|router)\.(get|post|put|delete|patch|options|head)\s*\(\s*[\"']([^\"']+)[\"']"
)


def extract_routes(source_path: Path) -> list[dict]:
    """
    Extract routes from @app.get, @router.post, etc.
    """
    source_path = Path(source_path).resolve()
    routes = []

    for rel_path in iter_python_files(source_path):
        try:
            full_path = source_path / rel_path
            content = read_file_safe(full_path)
            if not content:
                continue

            file_str = str(rel_path).replace("\\", "/")

            for match in ROUTE_PATTERN.finditer(content):
                router_type = match.group(1)
                method = match.group(2).upper()
                path = match.group(3)

                # Try to find handler name (next def)
                handler = ""
                pos = match.end()
                handler_match = re.search(r"\ndef\s+(\w+)\s*\(", content[pos : pos + 200])
                if handler_match:
                    handler = handler_match.group(1)

                routes.append({
                    "path": path,
                    "method": method,
                    "handler": handler,
                    "file": file_str,
                    "router_type": router_type,
                })
        except Exception as e:
            logger.warning("Skipping file %s: %s", rel_path, e)
            continue

    return routes
