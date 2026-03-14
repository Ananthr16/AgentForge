"""API route definitions."""

from fastapi import APIRouter

from .repos import router as repos_router
from .runs import router as runs_router

router = APIRouter()


@router.get("/")
def root():
    """Root endpoint."""
    return {"message": "AgentForge API", "status": "ok"}


@router.get("/health")
def health():
    """Health check endpoint."""
    return {"status": "healthy"}


router.include_router(repos_router, prefix="/repos", tags=["repos"])
router.include_router(runs_router, prefix="/runs", tags=["runs"])
