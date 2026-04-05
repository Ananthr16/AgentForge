"""Dependency installer - supports requirements.txt, pyproject.toml, setup.py, setup.cfg, Pipfile."""

import logging
import subprocess
from pathlib import Path
from typing import Optional

from .common import get_execution_python, get_workspace_path

logger = logging.getLogger(__name__)


def _detect_install_strategy(workspace: Path) -> tuple[str, list[str]]:
    """
    Detect which dependency file exists and return (strategy_name, pip_args).
    Priority: requirements.txt > pyproject.toml > setup.py/setup.cfg > Pipfile
    """
    python_exe = get_execution_python()

    req_file = workspace / "requirements.txt"
    if req_file.exists():
        return "requirements.txt", [python_exe, "-m", "pip", "install", "-r", str(req_file), "-q"]

    pyproject = workspace / "pyproject.toml"
    if pyproject.exists():
        return "pyproject.toml", [python_exe, "-m", "pip", "install", str(workspace), "-q"]

    setup_py = workspace / "setup.py"
    setup_cfg = workspace / "setup.cfg"
    if setup_py.exists() or setup_cfg.exists():
        label = "setup.py" if setup_py.exists() else "setup.cfg"
        return label, [python_exe, "-m", "pip", "install", str(workspace), "-q"]

    pipfile = workspace / "Pipfile"
    if pipfile.exists():
        return "Pipfile", [python_exe, "-m", "pip", "install", str(workspace), "-q"]

    return "", []


def _workspace_mentions_fastapi(workspace: Path) -> bool:
    """Check common dependency files for fastapi reference."""
    for filename in ["requirements.txt", "pyproject.toml", "setup.py", "setup.cfg", "Pipfile"]:
        dep_file = workspace / filename
        if dep_file.exists():
            try:
                if "fastapi" in dep_file.read_text(errors="ignore").lower():
                    return True
            except Exception:
                pass
    return False


def install_dependencies(run_id: str, timeout_seconds: int = 120) -> dict:
    """
    Install dependencies from the best available dependency file.
    Supports: requirements.txt, pyproject.toml, setup.py, setup.cfg, Pipfile.
    Returns dict with: attempted, succeeded, message, stdout, stderr.
    """
    workspace = get_workspace_path(run_id)

    result = {
        "attempted": False,
        "succeeded": False,
        "message": "Skipped - no dependency file found",
        "stdout": "",
        "stderr": "",
    }

    strategy, pip_args = _detect_install_strategy(workspace)
    if not strategy:
        return result

    result["attempted"] = True
    result["message"] = f"Installing from {strategy}"
    python_exe = get_execution_python()

    try:
        version_out = subprocess.run(
            [python_exe, "--version"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        logger.debug(
            "dependency install: python=%s version=%s",
            python_exe,
            (version_out.stdout or version_out.stderr or "").strip(),
        )
    except Exception:
        pass

    try:
        proc = subprocess.run(
            pip_args,
            cwd=str(workspace),
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
        )
        result["stdout"] = proc.stdout or ""
        result["stderr"] = proc.stderr or ""
        result["succeeded"] = proc.returncode == 0
        result["message"] = f"Installed from {strategy}" if result["succeeded"] else f"pip install failed: {proc.stderr[:200]}"

        # FastAPI TestClient requires httpx; install it when FastAPI is present
        if result["succeeded"] and _workspace_mentions_fastapi(workspace):
            try:
                proc2 = subprocess.run(
                    [python_exe, "-m", "pip", "install", "httpx", "-q"],
                    cwd=str(workspace),
                    capture_output=True,
                    text=True,
                    timeout=60,
                )
                result["stdout"] += (proc2.stdout or "")
                result["stderr"] += (proc2.stderr or "")
                if proc2.returncode != 0:
                    logger.debug("httpx install failed (non-fatal): %s", proc2.stderr[:200])
            except Exception as e:
                logger.debug("httpx install failed (non-fatal): %s", e)
    except subprocess.TimeoutExpired:
        result["message"] = "Dependency install timed out"
        result["succeeded"] = False
    except FileNotFoundError:
        result["message"] = "pip not found"
        result["succeeded"] = False
    except Exception as e:
        result["message"] = str(e)[:200]
        result["succeeded"] = False

    return result
