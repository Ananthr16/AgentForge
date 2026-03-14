"""Parse dependency files (requirements.txt, pyproject.toml)."""

import re
from pathlib import Path

from .common import read_file_safe


def _parse_requirements(content: str) -> list[str]:
    """Extract package names from requirements.txt."""
    deps = []
    for line in content.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        # Remove version specifiers: package==1.0, package>=1.0, package[extra]
        match = re.match(r"^([a-zA-Z0-9_-]+)", line)
        if match:
            deps.append(match.group(1).lower())
    return deps


def _parse_pyproject(content: str) -> list[str]:
    """Simple extraction of dependencies from pyproject.toml."""
    deps = []
    in_deps = False
    for line in content.splitlines():
        stripped = line.strip()
        if stripped.startswith("[project]"):
            in_deps = True
            continue
        if in_deps and stripped.startswith("["):
            break
        if in_deps and "dependencies" in stripped and "=" in stripped:
            # dependencies = [...]
            match = re.search(r'\[(.*?)\]', stripped)
            if match:
                inner = match.group(1)
                for m in re.finditer(r'"([a-zA-Z0-9_-]+)', inner):
                    deps.append(m.group(1).lower())
            continue
        if in_deps and (stripped.startswith('"') or stripped.startswith("'")):
            match = re.match(r'["\']([a-zA-Z0-9_-]+)', stripped)
            if match:
                deps.append(match.group(1).lower())
    return deps


def parse_dependencies(source_path: Path) -> dict:
    """
    Parse requirements.txt and pyproject.toml.
    """
    source_path = Path(source_path).resolve()
    dependency_files = []
    all_deps = []

    # requirements.txt
    req_path = source_path / "requirements.txt"
    if req_path.exists():
        dependency_files.append("requirements.txt")
        content = read_file_safe(req_path)
        if content:
            all_deps.extend(_parse_requirements(content))

    # pyproject.toml
    pyproject_path = source_path / "pyproject.toml"
    if pyproject_path.exists():
        dependency_files.append("pyproject.toml")
        content = read_file_safe(pyproject_path)
        if content:
            all_deps.extend(_parse_pyproject(content))

    return {
        "dependency_files": dependency_files,
        "dependencies": list(dict.fromkeys(all_deps)),
    }
