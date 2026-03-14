"""Test Execution Engine - prepare workspace, run pytest, capture results."""

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..config import config
from ..utils.memory_engine.iteration_memory_manager import (
    load_iteration_memory,
    save_iteration_memory,
)
from ..utils.memory_engine.run_memory_manager import load_run_memory
from ..utils.memory_engine.common import load_json, save_json
from ..utils.execution_engine.common import (
    get_execution_dir,
    get_iteration_dir,
    get_workspace_path,
    to_project_relative,
)
from ..utils.execution_engine.workspace_manager import prepare_workspace, workspace_exists
from ..utils.execution_engine.test_writer import write_tests_to_workspace
from ..utils.execution_engine.test_validator import validate_generated_tests
from ..utils.execution_engine.dependency_installer import install_dependencies
from ..utils.execution_engine.pytest_runner import run_pytest
from ..utils.execution_engine.result_parser import parse_pytest_output

logger = logging.getLogger(__name__)


def _validate_run_id(run_id: str) -> Optional[str]:
    """Validate run_id to prevent path traversal. Returns error code or None."""
    if not run_id or not isinstance(run_id, str):
        return "run_not_found"
    if ".." in run_id or "/" in run_id or "\\" in run_id:
        return "run_not_found"
    return None


def _run_path(run_id: str) -> Path:
    return config.RUN_STORAGE_PATH / run_id


def _resolve_source_root(repo_id: str, global_context: dict) -> Optional[Path]:
    """Resolve repo source path from metadata or default layout."""
    meta = global_context.get("repo_metadata") or {}
    source_path = meta.get("source_path")
    if source_path:
        p = Path(source_path)
        if p.exists():
            return p
    default = config.REPO_STORAGE_PATH / repo_id / "source"
    if default.exists():
        return default
    return None


def _load_generated_tests(run_id: str, iteration: Optional[int]) -> tuple[Optional[dict], Optional[str]]:
    """
    Load generated_tests.json from run artifacts or iteration.
    Returns (data, error). error is None on success, or "missing" / "malformed".
    """
    run_path = _run_path(run_id)
    # Try iteration-local first if iteration provided
    if iteration is not None:
        iter_path = run_path / "iterations" / f"iteration_{iteration}" / "generated_tests.json"
        if iter_path.exists():
            data = load_json(iter_path)
            if data is not None:
                return data, None
            return None, "malformed"
    # Fall back to run-level artifacts
    artifact_path = run_path / "artifacts" / "generated_tests.json"
    if not artifact_path.exists():
        return None, "missing"
    data = load_json(artifact_path)
    if data is not None:
        return data, None
    return None, "malformed"


def _resolve_effective_source_root(source_root: Path) -> Path:
    """
    Resolve the effective project root for execution.
    If the source has exactly one top-level directory that contains Python files,
    treat that as the real project root (common when ZIPs wrap a single folder).
    Otherwise use source_root as-is.
    """
    items = [p for p in source_root.iterdir() if not p.name.startswith(".")]
    if len(items) != 1:
        return source_root
    single = items[0]
    if not single.is_dir():
        return source_root
    # Check it looks like a Python project (has .py files)
    if not any(single.rglob("*.py")):
        return source_root
    return single


def _copy_repo_to_workspace(run_id: str, source_root: Path) -> tuple[bool, Optional[str]]:
    """Copy repo source into workspace."""
    import shutil

    effective_source = _resolve_effective_source_root(source_root)
    workspace = get_workspace_path(run_id)
    if not workspace.exists():
        return False, "Workspace does not exist"
    try:
        for item in effective_source.iterdir():
            dest = workspace / item.name
            if item.is_dir():
                shutil.copytree(item, dest, dirs_exist_ok=True)
            else:
                shutil.copy2(item, dest)
        return True, None
    except OSError as e:
        return False, str(e)


def prepare_execution(run_id: str, iteration: int) -> Dict[str, Any]:
    """
    Prepare execution workspace: create workspace, copy repo, write tests.
    Returns response dict or error dict.
    """
    err = _validate_run_id(run_id)
    if err:
        return {"error": err, "detail": "Run not found"}
    run_path = _run_path(run_id)
    if not run_path.exists():
        return {"error": "run_not_found", "detail": "Run not found"}

    iter_path = run_path / "iterations" / f"iteration_{iteration}"
    if not iter_path.exists():
        return {"error": "iteration_not_found", "detail": "Iteration not found"}

    run_memory = load_run_memory(run_path)
    if not run_memory:
        return {"error": "run_not_found", "detail": "Run memory not found"}

    repo_id = run_memory.get("repo_id")
    if not repo_id:
        return {"error": "repo_missing", "detail": "Run has no repo_id"}

    gc = run_memory.get("global_context") or {}
    source_root = _resolve_source_root(repo_id, gc)
    if not source_root or not source_root.exists():
        return {"error": "repo_source_missing", "detail": "Repo source path not found"}

    gt, load_err = _load_generated_tests(run_id, iteration)
    if load_err == "missing":
        return {"error": "generated_tests_missing", "detail": "generated_tests.json not found"}
    if load_err == "malformed":
        return {"error": "malformed_generated_tests", "detail": "generated_tests.json is invalid JSON"}
    if not gt:
        return {"error": "generated_tests_missing", "detail": "generated_tests.json not found"}

    tests = gt.get("tests")
    if not isinstance(tests, list):
        return {"error": "malformed_generated_tests", "detail": "generated_tests.json has no valid tests list"}

    valid, validation_failure = validate_generated_tests(tests)
    if not valid and validation_failure:
        iter_dir = get_iteration_dir(run_id, iteration)
        iter_dir.mkdir(parents=True, exist_ok=True)
        exec_result = {
            "run_id": run_id,
            "iteration": iteration,
            "status": "validation_failed",
            "validation_failed": True,
            "reason": validation_failure.get("reason", "Invalid generated test imports"),
            "forbidden_patterns_found": validation_failure.get("forbidden_patterns_found", []),
            "affected_test_files": validation_failure.get("affected_test_files", []),
            "tests_passed": 0,
            "tests_failed": 0,
            "tests_errors": 0,
            "tests_skipped": 0,
            "summary_line": "Validation failed: forbidden imports in generated tests",
        }
        exec_result_path = iter_dir / "execution_results.json"
        save_json(exec_result_path, exec_result)
        return {
            "error": "invalid_generated_tests",
            "detail": validation_failure.get("reason", "Generated tests contain forbidden imports."),
            "validation_failure": validation_failure,
        }

    ok, err = prepare_workspace(run_id)
    if not ok:
        return {"error": "workspace_failed", "detail": err or "Workspace creation failed"}

    ok, err = _copy_repo_to_workspace(run_id, source_root)
    if not ok:
        return {"error": "copy_failed", "detail": err or "Failed to copy repo to workspace"}

    written, _ = write_tests_to_workspace(run_id, tests)
    if written == 0 and tests:
        return {"error": "write_failed", "detail": "Failed to write test files"}

    workspace_rel = to_project_relative(get_workspace_path(run_id))

    return {
        "run_id": run_id,
        "iteration": iteration,
        "status": "workspace_prepared",
        "workspace_path": workspace_rel,
        "tests_written": written,
    }


def run_execution(run_id: str, iteration: int) -> Dict[str, Any]:
    """
    Run pytest in workspace, parse results, save artifacts, update iteration memory.
    Returns response dict or error dict.
    """
    err = _validate_run_id(run_id)
    if err:
        return {"error": err, "detail": "Run not found"}
    run_path = _run_path(run_id)
    if not run_path.exists():
        return {"error": "run_not_found", "detail": "Run not found"}

    iter_path = run_path / "iterations" / f"iteration_{iteration}"
    if not iter_path.exists():
        return {"error": "iteration_not_found", "detail": "Iteration not found"}

    # Prepare workspace if missing
    if not workspace_exists(run_id):
        prep = prepare_execution(run_id, iteration)
        if "error" in prep:
            return prep

    workspace = get_workspace_path(run_id)
    if not workspace.exists():
        return {"error": "workspace_missing", "detail": "Workspace not prepared"}

    dep_result = install_dependencies(run_id)
    pytest_result = run_pytest(run_id)

    if not pytest_result["success"] and pytest_result["exit_code"] != 1:
        # exit_code 1 = some tests failed, which is valid
        if "timed out" in pytest_result.get("stderr", "") or "not found" in pytest_result.get("stderr", ""):
            return {
                "error": "pytest_failed",
                "detail": pytest_result.get("stderr", "pytest execution failed"),
            }

    workspace_rel = to_project_relative(workspace)
    exec_results = parse_pytest_output(
        stdout=pytest_result.get("stdout", ""),
        stderr=pytest_result.get("stderr", ""),
        exit_code=pytest_result.get("exit_code", -1),
        run_id=run_id,
        iteration=iteration,
        workspace_path=workspace_rel,
        dependency_install=dep_result,
    )

    raw_output = pytest_result.get("stdout", "") + "\n" + pytest_result.get("stderr", "")
    if exec_results.get("tests_failed", 0) > 0 and raw_output:
        exec_results["failure_snippet"] = raw_output[-2000:].strip()

    exec_dir = get_execution_dir(run_id)
    exec_dir.mkdir(parents=True, exist_ok=True)

    # Save latest_execution.json and latest_pytest_output.log
    latest_result_path = exec_dir / "latest_execution.json"
    if not save_json(latest_result_path, exec_results):
        return {"error": "save_failed", "detail": "Failed to save latest_execution.json"}

    latest_log_path = exec_dir / "latest_pytest_output.log"
    try:
        latest_log_path.write_text(raw_output, encoding="utf-8")
    except OSError:
        pass

    # Save iteration-specific artifacts
    iter_dir = get_iteration_dir(run_id, iteration)
    iter_dir.mkdir(parents=True, exist_ok=True)
    iter_result_path = iter_dir / "execution_results.json"
    if not save_json(iter_result_path, exec_results):
        return {"error": "save_failed", "detail": "Failed to save execution_results.json"}

    iter_log_path = iter_dir / "pytest_output.log"
    try:
        iter_log_path.write_text(raw_output, encoding="utf-8")
    except OSError:
        pass

    # Update iteration memory
    iter_memory = load_iteration_memory(run_path, iteration)
    if iter_memory is not None:
        iter_memory["execution_results"] = exec_results
        save_iteration_memory(run_path, iteration, iter_memory)

    result_rel = to_project_relative(iter_result_path)

    return {
        "run_id": run_id,
        "iteration": iteration,
        "status": "executed",
        "tests_passed": exec_results.get("tests_passed", 0),
        "tests_failed": exec_results.get("tests_failed", 0),
        "tests_errors": exec_results.get("tests_errors", 0),
        "execution_result_path": result_rel,
    }


def get_latest_execution(run_id: str) -> Optional[Dict[str, Any]]:
    """Get latest execution summary for a run."""
    if _validate_run_id(run_id):
        return None
    exec_dir = get_execution_dir(run_id)
    latest_path = exec_dir / "latest_execution.json"
    if not latest_path.exists():
        return None
    return load_json(latest_path)


def get_iteration_execution(run_id: str, iteration: int) -> Optional[Dict[str, Any]]:
    """Get execution results for a specific iteration."""
    if _validate_run_id(run_id):
        return None
    iter_dir = get_iteration_dir(run_id, iteration)
    result_path = iter_dir / "execution_results.json"
    if not result_path.exists():
        return None
    return load_json(result_path)
