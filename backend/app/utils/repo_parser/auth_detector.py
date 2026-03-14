"""Detect auth-related files and usages."""

import logging
from pathlib import Path

from .common import iter_python_files, read_file_safe

logger = logging.getLogger(__name__)

AUTH_INDICATORS = [
    "OAuth2PasswordBearer",
    "Depends(get_current_user)",
    "get_current_user",
    "HTTPBearer",
    "HTTPBasic",
    "HTTPAuthorizationCredentials",
]

AUTH_FILENAME_PARTS = ("auth", "jwt", "token", "security", "login")


def _is_auth_filename(rel_path: Path) -> bool:
    """Check if filename suggests auth-related."""
    name_lower = rel_path.name.lower()
    return any(part in name_lower for part in AUTH_FILENAME_PARTS)


def detect_auth(source_path: Path) -> dict:
    """
    Detect auth-related files and usages.
    """
    source_path = Path(source_path).resolve()
    files: list[str] = []
    indicators_found: list[str] = []
    routes_or_files_of_interest: list[str] = []

    for rel_path in iter_python_files(source_path):
        try:
            full_path = source_path / rel_path
            content = read_file_safe(full_path)
            if not content:
                continue

            file_str = str(rel_path).replace("\\", "/")
            found_in_file = []

            for ind in AUTH_INDICATORS:
                if ind in content:
                    found_in_file.append(ind)
                    if ind not in indicators_found:
                        indicators_found.append(ind)

            if found_in_file or _is_auth_filename(rel_path):
                if file_str not in files:
                    files.append(file_str)
                if found_in_file:
                    routes_or_files_of_interest.append(file_str)
        except Exception as e:
            logger.warning("Skipping file %s: %s", rel_path, e)
            continue

    return {
        "files": files,
        "indicators_found": indicators_found,
        "routes_or_files_of_interest": routes_or_files_of_interest,
    }
