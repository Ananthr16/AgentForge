"""Repository parsing service - deterministic extraction of repo structure."""

import json
import logging
from pathlib import Path
from typing import Optional

from sqlalchemy.orm import Session

from ..config import config
from ..models.repository import Repository
from ..utils.repo_parser.auth_detector import detect_auth
from ..utils.repo_parser.database_detector import detect_database
from ..utils.repo_parser.dependency_parser import parse_dependencies
from ..utils.repo_parser.fastapi_detector import detect_fastapi_entrypoints
from ..utils.repo_parser.file_scanner import scan_repo_structure
from ..utils.repo_parser.model_detector import detect_models
from ..utils.repo_parser.route_extractor import extract_routes
from ..utils.repo_parser.schema_detector import detect_schemas
from ..utils.repo_parser.service_detector import detect_services

logger = logging.getLogger(__name__)

ARTIFACT_FILES = [
    "repo_structure.json",
    "dependency_summary.json",
    "route_inventory.json",
    "schema_inventory.json",
    "service_inventory.json",
    "model_inventory.json",
    "auth_summary.json",
    "database_summary.json",
]


def _get_repo_by_id(db: Session, repo_id: str) -> Optional[Repository]:
    """Fetch repository by id."""
    return db.get(Repository, repo_id)


def _source_path_for_repo(repo_id: str) -> Path:
    """Get source path for a repo."""
    return config.REPO_STORAGE_PATH / repo_id / "source"


def _artifacts_path_for_repo(repo_id: str) -> Path:
    """Get artifacts directory for a repo."""
    return config.REPO_STORAGE_PATH / repo_id / "artifacts"


def parse_repository(repo_id: str, db: Session) -> Optional[dict]:
    """
    Parse repository and save artifacts.
    Returns response dict with artifact paths.
    """
    repo = _get_repo_by_id(db, repo_id)
    if not repo:
        return None

    source_path = _source_path_for_repo(repo_id)
    if not source_path.exists():
        return None

    artifacts_dir = _artifacts_path_for_repo(repo_id)
    artifacts_dir.mkdir(parents=True, exist_ok=True)

    artifacts_base = f"backend/data/repos/{repo_id}/artifacts"

    # Run all parsers (skip on individual failure, do not abort)
    try:
        repo_structure = scan_repo_structure(source_path, repo_id)
        repo_structure["fastapi_entrypoints"] = detect_fastapi_entrypoints(source_path)
    except Exception as e:
        logger.warning("file_scanner/fastapi_detector failed: %s", e)
        repo_structure = {"repo_id": repo_id, "python_files": [], "total_python_files": 0}

    try:
        dependency_summary = parse_dependencies(source_path)
    except Exception as e:
        logger.warning("dependency_parser failed: %s", e)
        dependency_summary = {"dependency_files": [], "dependencies": []}

    try:
        route_inventory = {"routes": extract_routes(source_path)}
    except Exception as e:
        logger.warning("route_extractor failed: %s", e)
        route_inventory = {"routes": []}

    try:
        schema_inventory = {"schemas": detect_schemas(source_path)}
    except Exception as e:
        logger.warning("schema_detector failed: %s", e)
        schema_inventory = {"schemas": []}

    try:
        service_inventory = {"services": detect_services(source_path)}
    except Exception as e:
        logger.warning("service_detector failed: %s", e)
        service_inventory = {"services": []}

    try:
        model_inventory = {"models": detect_models(source_path)}
    except Exception as e:
        logger.warning("model_detector failed: %s", e)
        model_inventory = {"models": []}

    try:
        auth_summary = detect_auth(source_path)
    except Exception as e:
        logger.warning("auth_detector failed: %s", e)
        auth_summary = {"files": [], "indicators_found": [], "routes_or_files_of_interest": []}

    try:
        database_summary = detect_database(source_path)
    except Exception as e:
        logger.warning("database_detector failed: %s", e)
        database_summary = {"files": [], "indicators_found": []}

    # Save artifacts
    artifacts_map = {
        "repo_structure.json": repo_structure,
        "dependency_summary.json": dependency_summary,
        "route_inventory.json": route_inventory,
        "schema_inventory.json": schema_inventory,
        "service_inventory.json": service_inventory,
        "model_inventory.json": model_inventory,
        "auth_summary.json": auth_summary,
        "database_summary.json": database_summary,
    }

    for filename, data in artifacts_map.items():
        out_path = artifacts_dir / filename
        try:
            out_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except Exception as e:
            logger.warning("Failed to save %s: %s", filename, e)

    return {
        "repo_id": repo_id,
        "status": "parsed",
        "artifacts": {
            "repo_structure": f"{artifacts_base}/repo_structure.json",
            "route_inventory": f"{artifacts_base}/route_inventory.json",
            "schema_inventory": f"{artifacts_base}/schema_inventory.json",
            "service_inventory": f"{artifacts_base}/service_inventory.json",
            "model_inventory": f"{artifacts_base}/model_inventory.json",
            "auth_summary": f"{artifacts_base}/auth_summary.json",
            "database_summary": f"{artifacts_base}/database_summary.json",
            "dependency_summary": f"{artifacts_base}/dependency_summary.json",
        },
    }


def get_artifacts(repo_id: str, db: Session) -> Optional[dict]:
    """
    Get artifact paths for a repo if they exist.
    Returns None if repo not found or artifacts don't exist.
    """
    repo = _get_repo_by_id(db, repo_id)
    if not repo:
        return None

    artifacts_dir = _artifacts_path_for_repo(repo_id)
    if not artifacts_dir.exists():
        return None

    artifacts_base = f"backend/data/repos/{repo_id}/artifacts"
    artifact_paths = {}

    for name in [
        "repo_structure",
        "route_inventory",
        "schema_inventory",
        "service_inventory",
        "model_inventory",
        "auth_summary",
        "database_summary",
        "dependency_summary",
    ]:
        fpath = artifacts_dir / f"{name}.json"
        if fpath.exists():
            artifact_paths[name] = f"{artifacts_base}/{name}.json"

    if not artifact_paths:
        return None

    return {
        "repo_id": repo_id,
        "artifacts": artifact_paths,
    }
