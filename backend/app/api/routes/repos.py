"""Repository import and parse API routes."""

import logging
import shutil
import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ...db import get_db
from ...schemas.repos import (
    RepositoryArtifactsResponse,
    RepositoryGraphBuildResponse,
    RepositoryGraphResponse,
    RepositoryImportResponse,
    RepositoryParseResponse,
)
from ...config import config
from ...models.repository import Repository
from ...services.repo_graph_service import build_repo_graph, get_repo_graph
from ...services.repo_parser_service import get_artifacts, parse_repository
from ...services.repo_service import import_repository
from ...utils.zip_utils import ZipValidationError

logger = logging.getLogger(__name__)

router = APIRouter()


def _validate_repo_id(repo_id: str) -> bool:
    """Validate repo_id to prevent path traversal."""
    if not repo_id or not isinstance(repo_id, str):
        return False
    if ".." in repo_id or "/" in repo_id or "\\" in repo_id:
        return False
    return True


@router.post("/import", response_model=RepositoryImportResponse)
def import_repo(
    file: UploadFile = File(..., description="ZIP archive of the repository"),
    db: Session = Depends(get_db),
):
    """
    Import a repository from a ZIP file.
    Validates, extracts, and registers the repository.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing file")

    if not file.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="File must have .zip extension")

    # Save upload to temp file for validation and extraction
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".zip") as tmp:
            content = file.file.read()
            if len(content) > 200 * 1024 * 1024:  # 200 MB
                raise HTTPException(status_code=413, detail="ZIP exceeds maximum size of 200 MB")
            tmp.write(content)
            tmp_path = Path(tmp.name)
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to save upload")
        raise HTTPException(status_code=500, detail="Failed to process upload") from e

    try:
        result = import_repository(
            zip_path=tmp_path,
            filename=file.filename,
            db=db,
        )
        return result
    except ZipValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Repository import failed")
        raise HTTPException(status_code=500, detail="Unexpected import failure") from e
    finally:
        tmp_path.unlink(missing_ok=True)


@router.delete("/{repo_id}")
def delete_repo(repo_id: str, db: Session = Depends(get_db)):
    """
    Delete a repository and all its artifacts.
    """
    if not _validate_repo_id(repo_id):
        raise HTTPException(status_code=404, detail="Repository not found")

    repo_path = config.REPO_STORAGE_PATH / repo_id
    if not repo_path.exists() or not repo_path.is_dir():
        raise HTTPException(status_code=404, detail="Repository not found")

    try:
        shutil.rmtree(repo_path)
    except OSError as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete repository: {e}") from e

    repo_record = db.get(Repository, repo_id)
    if repo_record:
        db.delete(repo_record)
        db.commit()

    return {"status": "deleted", "repo_id": repo_id}


@router.post("/{repo_id}/parse", response_model=RepositoryParseResponse)
def parse_repo(
    repo_id: str,
    db: Session = Depends(get_db),
):
    """
    Parse an imported repository and generate artifacts.
    """
    result = parse_repository(repo_id, db)
    if result is None:
        raise HTTPException(status_code=404, detail="Repository not found or source path missing")
    return result


@router.get("/{repo_id}/artifacts", response_model=RepositoryArtifactsResponse)
def get_repo_artifacts(
    repo_id: str,
    db: Session = Depends(get_db),
):
    """
    Get saved parser artifacts for a repository.
    """
    result = get_artifacts(repo_id, db)
    if result is None:
        raise HTTPException(status_code=404, detail="Repository not found or artifacts not yet generated")
    return result


@router.post("/{repo_id}/graph", response_model=RepositoryGraphBuildResponse)
def build_graph(
    repo_id: str,
    db: Session = Depends(get_db),
):
    """
    Build repository knowledge graph from parser artifacts.
    """
    result = build_repo_graph(repo_id, db)
    if result is None:
        raise HTTPException(status_code=404, detail="Repository not found or artifacts path missing")
    if "error" in result:
        if result["error"] == "missing_artifacts":
            missing = result.get("missing", [])
            raise HTTPException(
                status_code=400,
                detail=f"Required parser artifacts missing: {', '.join(missing)}. Run POST /repos/{{repo_id}}/parse first.",
            )
        if result["error"] == "save_failed":
            raise HTTPException(status_code=500, detail=result.get("detail", "Graph save failed"))
        raise HTTPException(status_code=500, detail="Graph build failed")
    return result


@router.get("/{repo_id}/graph", response_model=RepositoryGraphResponse)
def get_graph(
    repo_id: str,
    db: Session = Depends(get_db),
):
    """
    Get saved repository graph.
    """
    result = get_repo_graph(repo_id, db)
    if result is None:
        raise HTTPException(status_code=404, detail="Repository not found or graph not yet built")
    return result
