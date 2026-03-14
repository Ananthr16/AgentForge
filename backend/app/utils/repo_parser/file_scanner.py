"""Scan repository file tree."""

from pathlib import Path

from .common import iter_python_files


def scan_repo_structure(source_path: Path, repo_id: str) -> dict:
    """
    Scan repository and produce repo_structure artifact.
    """
    source_path = Path(source_path).resolve()
    python_files = iter_python_files(source_path)
    python_file_strs = [str(p).replace("\\", "/") for p in python_files]

    # Group by top-level directory if useful
    by_dir: dict[str, list[str]] = {}
    for pf in python_file_strs:
        parts = pf.split("/")
        if len(parts) > 1:
            top = parts[0]
            if top not in by_dir:
                by_dir[top] = []
            by_dir[top].append(pf)
        else:
            if "" not in by_dir:
                by_dir[""] = []
            by_dir[""].append(pf)

    return {
        "repo_id": repo_id,
        "python_files": python_file_strs,
        "total_python_files": len(python_files),
        "by_directory": by_dir,
    }
