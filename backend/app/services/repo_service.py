"""Repository intake service - validates, extracts, and registers ZIP uploads."""

import json
import os
import logging
import secrets
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from ..config import config
from ..models.repository import Repository
from ..schemas.repos import RepositoryImportResponse
from ..utils.zip_utils import ZipValidationError, extract_zip_safely, validate_zip_file

logger = logging.getLogger(__name__)

# FastAPI indicators for framework detection
FASTAPI_INDICATORS = [
    "from fastapi import FastAPI",
    "import fastapi",
    "APIRouter(",
    "@app.get",
    "@app.post",
    "@router.get",
    "@router.post",
]


def _generate_repo_id() -> str:
    """Generate a unique repo_id (e.g. repo_ab12cd34)."""
    suffix = secrets.token_hex(4)
    return f"repo_{suffix}"


def _derive_name_from_filename(filename: str, repo_id: str) -> str:
    """Derive repository name from uploaded filename or fallback to repo_id."""
    if not filename:
        return repo_id
    name = filename.strip()
    if name.lower().endswith(".zip"):
        name = name[:-4]
    return name if name else repo_id


def _detect_python(source_path: Path) -> bool:
    """Check if at least one .py file exists."""
    for _ in source_path.rglob("*.py"):
        return True
    return False


def _detect_fastapi(source_path: Path) -> tuple[bool, list[str]]:
    """
    Search extracted files for FastAPI indicators.
    Returns (is_fastapi, list of indicators found).
    """
    found: list[str] = []
    for py_file in source_path.rglob("*.py"):
        try:
            content = py_file.read_text(encoding="utf-8", errors="ignore")
            for indicator in FASTAPI_INDICATORS:
                if indicator in content:
                    found.append(indicator)
        except (OSError, UnicodeDecodeError):
            continue

    is_fastapi = len(found) > 0
    return is_fastapi, list(set(found))


def _write_metadata(
    repo_dir: Path,
    repo_id: str,
    name: str,
    framework_detected: str,
    source_path: str,
    python_detected: bool,
    fastapi_indicators: list[str],
) -> Path:
    """Write metadata.json to repo directory."""
    metadata = {
        "repo_id": repo_id,
        "name": name,
        "framework_detected": framework_detected,
        "source_path": source_path,
        "created_at": datetime.utcnow().isoformat() + "Z",
        "python_files_detected": python_detected,
        "fastapi_indicators_found": fastapi_indicators,
    }
    metadata_path = repo_dir / "metadata.json"
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata_path


def import_repository(
    zip_path: Path,
    filename: str,
    db: Session,
) -> RepositoryImportResponse:
    """
    Full repository intake flow:
    1. Validate ZIP
    2. Generate repo_id
    3. Create repo directory
    4. Extract ZIP safely
    5. Detect Python/FastAPI
    6. Write metadata.json
    7. Store DB record
    8. Return response
    """
    zip_path = Path(zip_path)
    file_size = zip_path.stat().st_size

    validate_zip_file(zip_path, file_size)

    repo_id = _generate_repo_id()
    repo_dir = config.REPO_STORAGE_PATH / repo_id
    source_dir = repo_dir / "source"

    os.makedirs(source_dir, exist_ok=True)
    extract_zip_safely(zip_path, source_dir)

    python_detected = _detect_python(source_dir)
    is_fastapi, fastapi_indicators = _detect_fastapi(source_dir)
    framework_detected = "FastAPI" if is_fastapi else "unknown"
    name = _derive_name_from_filename(filename, repo_id)

    source_path_full = config.REPO_STORAGE_PATH / repo_id / "source"
    try:
        source_path_str = str(source_path_full.relative_to(config.PROJECT_ROOT))
    except ValueError:
        source_path_str = str(source_path_full)
    metadata_path = _write_metadata(
        repo_dir=repo_dir,
        repo_id=repo_id,
        name=name,
        framework_detected=framework_detected,
        source_path=source_path_str,
        python_detected=python_detected,
        fastapi_indicators=fastapi_indicators,
    )

    repo_record = Repository(
        id=repo_id,
        name=name,
        framework_detected=framework_detected,
        source_path=source_path_str,
        metadata_path=str(metadata_path),
        created_at=datetime.utcnow(),
    )
    db.add(repo_record)
    db.commit()

    logger.info(
        "Repository imported",
        extra={
            "repo_id": repo_id,
            "repo_name": name,
            "framework_detected": framework_detected,
        },
    )

    return RepositoryImportResponse(
        repo_id=repo_id,
        status="imported",
        name=name,
        framework_detected=framework_detected,
        source_path=source_path_str,
    )
