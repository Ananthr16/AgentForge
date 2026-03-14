"""Application configuration loaded from environment variables."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env from project root (parent of backend/) so values override config defaults
_project_root = Path(__file__).resolve().parent.parent.parent
load_dotenv(_project_root / ".env")


def _get_backend_path() -> Path:
    """Get the backend directory path (parent of app)."""
    return Path(__file__).resolve().parent.parent


def _resolve_path(env_var: str, default: Path) -> Path:
    """Resolve path from env or default; ensure no duplicated segments."""
    value = os.getenv(env_var)
    if value:
        p = Path(value)
        return p.resolve() if not p.is_absolute() else p
    return default.resolve()


class Config:
    """Application configuration with environment variable overrides."""

    APP_NAME: str = os.getenv("APP_NAME", "AgentForge")
    APP_ENV: str = os.getenv("APP_ENV", "development")

    # Base paths - defaults: backend/data, backend/data/repos, backend/data/runs, backend/logs
    _backend = _get_backend_path()
    PROJECT_ROOT: Path = _backend.parent
    DATA_DIR: Path = _resolve_path("DATA_DIR", _backend / "data")
    REPO_STORAGE_PATH: Path = _resolve_path("REPO_STORAGE_PATH", _backend / "data" / "repos")
    RUN_STORAGE_PATH: Path = _resolve_path("RUN_STORAGE_PATH", _backend / "data" / "runs")
    LOG_DIR: Path = _resolve_path("LOG_DIR", _backend / "logs")

    # Database: backend/data/agentforge.db
    DATABASE_PATH: Path = DATA_DIR / "agentforge.db"

    # Bedrock / Nova
    BEDROCK_REGION: str = os.getenv("BEDROCK_REGION", "us-east-1")
    NOVA_TEXT_MODEL_ID: str = os.getenv("NOVA_TEXT_MODEL_ID", "us.amazon.nova-lite-v1:0")


config = Config()


def to_project_relative(path: Path) -> str:
    """Convert path to project-relative string (e.g. backend/data/runs/...)."""
    try:
        return str(Path(path).resolve().relative_to(config.PROJECT_ROOT))
    except ValueError:
        return str(path)
