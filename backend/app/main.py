"""AgentForge FastAPI application."""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.routes import router
from .config import config
from .core.logging import setup_logging
from .db import init_db


def ensure_data_directories() -> None:
    """Create data and log directories if they do not exist."""
    os.makedirs(config.DATA_DIR, exist_ok=True)
    os.makedirs(config.REPO_STORAGE_PATH, exist_ok=True)
    os.makedirs(config.RUN_STORAGE_PATH, exist_ok=True)
    os.makedirs(config.LOG_DIR, exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup and shutdown."""
    # Startup
    ensure_data_directories()
    init_db()
    setup_logging(config.LOG_DIR)
    logger = logging.getLogger(__name__)
    logger.info("AgentForge started", extra={"env": config.APP_ENV})
    logger.info(
        "AgentForge config loaded:\n  BEDROCK_REGION=%s\n  NOVA_TEXT_MODEL_ID=%s",
        config.BEDROCK_REGION,
        config.NOVA_TEXT_MODEL_ID,
    )
    yield
    # Shutdown
    logger.info("AgentForge shutting down")


app = FastAPI(
    title=config.APP_NAME,
    description="AI workspace for analyzing FastAPI repos, generating tests, and producing repair plans",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001", "http://127.0.0.1:3000", "http://127.0.0.1:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
