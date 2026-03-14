"""Pydantic schemas for repository API."""

from pydantic import BaseModel, Field


class RepositoryImportResponse(BaseModel):
    """Response for successful repository import."""

    repo_id: str = Field(..., description="Unique repository identifier")
    status: str = Field(default="imported", description="Import status")
    name: str = Field(..., description="Repository name")
    framework_detected: str = Field(..., description="Detected framework (FastAPI, unknown)")
    source_path: str = Field(..., description="Path to extracted source")


class RepositoryImportError(BaseModel):
    """Error response for import failures."""

    detail: str = Field(..., description="Error message")


class RepositoryParseResponse(BaseModel):
    """Response for successful repository parse."""

    repo_id: str = Field(..., description="Repository identifier")
    status: str = Field(default="parsed", description="Parse status")
    artifacts: dict[str, str] = Field(..., description="Paths to artifact files")


class RepositoryArtifactsResponse(BaseModel):
    """Response for GET artifacts - artifact paths and optional content."""

    repo_id: str = Field(..., description="Repository identifier")
    artifacts: dict[str, str] = Field(..., description="Paths to artifact files")


class RepositoryGraphBuildResponse(BaseModel):
    """Response for successful graph build."""

    repo_id: str = Field(..., description="Repository identifier")
    status: str = Field(default="graph_built", description="Build status")
    graph_path: str = Field(..., description="Project-relative path to repo_graph.json")
    node_count: int = Field(..., description="Number of graph nodes")
    edge_count: int = Field(..., description="Number of graph edges")


class RepositoryGraphResponse(BaseModel):
    """Response for GET graph - includes graph data."""

    repo_id: str = Field(..., description="Repository identifier")
    graph_path: str = Field(..., description="Project-relative path to repo_graph.json")
    node_count: int = Field(..., description="Number of graph nodes")
    edge_count: int = Field(..., description="Number of graph edges")
    graph: dict = Field(..., description="Full graph (nodes, edges, summary)")
