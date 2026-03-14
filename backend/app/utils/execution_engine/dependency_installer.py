"""Simple dependency installer - pip install -r requirements.txt."""

import logging
import subprocess
from pathlib import Path
from typing import Optional

from .common import get_execution_python, get_workspace_path

logger = logging.getLogger(__name__)


def install_dependencies(run_id: str, timeout_seconds: int = 120) -> dict:
    """
    If requirements.txt exists in workspace, run pip install -r requirements.txt.
    Returns dict with: attempted, succeeded, message, stdout, stderr.
    """
    workspace = get_workspace_path(run_id)
    req_file = workspace / "requirements.txt"

    result = {
        "attempted": False,
        "succeeded": False,
        "message": "Skipped - no requirements.txt",
        "stdout": "",
        "stderr": "",
    }

    if not req_file.exists():
        return result

    result["attempted"] = True
    result["message"] = "Installing from requirements.txt"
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
            [python_exe, "-m", "pip", "install", "-r", str(req_file), "-q"],
            cwd=str(workspace),
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
        )
        result["stdout"] = proc.stdout or ""
        result["stderr"] = proc.stderr or ""
        result["succeeded"] = proc.returncode == 0
        result["message"] = "Installed from requirements.txt" if result["succeeded"] else f"pip install failed: {proc.stderr[:200]}"

        # FastAPI TestClient requires httpx; install it when FastAPI is present
        if result["succeeded"] and "fastapi" in req_file.read_text().lower():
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
