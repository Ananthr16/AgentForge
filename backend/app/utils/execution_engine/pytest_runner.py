"""Run pytest in workspace and capture output."""

import logging
import os
import subprocess
from pathlib import Path
from typing import Optional

from .common import get_execution_python, get_workspace_path

logger = logging.getLogger(__name__)


def run_pytest(
    run_id: str,
    timeout_seconds: int = 300,
    maxfail: int = 50,
) -> dict:
    """
    Run pytest in workspace.
    Returns dict with: exit_code, stdout, stderr, success.
    """
    workspace = get_workspace_path(run_id)
    if not workspace.exists():
        return {
            "exit_code": -1,
            "stdout": "",
            "stderr": "Workspace does not exist",
            "success": False,
        }

    workspace_str = str(workspace.resolve())
    python_exe = get_execution_python()
    env = os.environ.copy()
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = workspace_str + (os.pathsep + existing if existing else "")

    try:
        version_out = subprocess.run(
            [python_exe, "--version"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        python_version = (version_out.stdout or version_out.stderr or "").strip()
    except Exception:
        python_version = "(unknown)"

    logger.debug(
        "pytest execution: python=%s version=%s cwd=%s PYTHONPATH=%s",
        python_exe,
        python_version,
        workspace_str,
        env["PYTHONPATH"],
    )

    cmd = [
        python_exe,
        "-m",
        "pytest",
        "-q",
        f"--maxfail={maxfail}",
        "--disable-warnings",
        ".",
    ]

    try:
        proc = subprocess.run(
            cmd,
            cwd=workspace_str,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
        )
        return {
            "exit_code": proc.returncode,
            "stdout": proc.stdout or "",
            "stderr": proc.stderr or "",
            "success": proc.returncode in (0, 1),  # 0=all pass, 1=some failed
        }
    except subprocess.TimeoutExpired:
        return {
            "exit_code": -1,
            "stdout": "",
            "stderr": "pytest timed out",
            "success": False,
        }
    except FileNotFoundError:
        return {
            "exit_code": -1,
            "stdout": "",
            "stderr": "pytest not found",
            "success": False,
        }
    except Exception as e:
        return {
            "exit_code": -1,
            "stdout": "",
            "stderr": str(e),
            "success": False,
        }
