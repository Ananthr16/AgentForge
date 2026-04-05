"""Pydantic schemas for runs API."""

from typing import Any, Optional

from pydantic import BaseModel, Field


class RunInitRequest(BaseModel):
    """Request to initialize a run."""

    repo_id: str = Field(..., description="Repository identifier")


class RunInitResponse(BaseModel):
    """Response for run initialization."""

    run_id: str = Field(..., description="Run identifier")
    repo_id: str = Field(..., description="Repository identifier")
    status: str = Field(default="initialized", description="Run status")
    run_memory_path: str = Field(..., description="Path to run_memory.json")


class RunMemoryResponse(BaseModel):
    """Response for GET run memory."""

    run_id: str = Field(..., description="Run identifier")
    repo_id: str = Field(..., description="Repository identifier")
    status: str = Field(..., description="Run status")
    current_iteration: int = Field(..., description="Current iteration number")
    memory: dict = Field(..., description="Full run memory")


class IterationCreateResponse(BaseModel):
    """Response for creating an iteration."""

    run_id: str = Field(..., description="Run identifier")
    iteration: int = Field(..., description="Iteration number")
    status: str = Field(default="iteration_created", description="Status")


class LoadArtifactsResponse(BaseModel):
    """Response for loading repo artifacts."""

    run_id: str = Field(..., description="Run identifier")
    status: str = Field(default="repo_artifacts_loaded", description="Status")
    loaded_artifacts: list[str] = Field(..., description="List of loaded artifact keys")


class IterationMemoryResponse(BaseModel):
    """Response for GET iteration memory."""

    run_id: str = Field(..., description="Run identifier")
    iteration: int = Field(..., description="Iteration number")
    memory: dict = Field(..., description="Iteration memory")


# --- Retrieval Engine ---


class RetrievalIndexResponse(BaseModel):
    """Response for POST retrieval index."""

    run_id: str = Field(..., description="Run identifier")
    status: str = Field(default="indexed", description="Index status")
    chunk_count: int = Field(..., description="Number of chunks indexed")
    index_path: str = Field(..., description="Path to retrieval_index.json")


class RetrievalIndexSummaryResponse(BaseModel):
    """Response for GET retrieval index."""

    run_id: str = Field(..., description="Run identifier")
    chunk_count: int = Field(..., description="Number of chunks")
    chunk_types: dict = Field(..., description="Counts by chunk type")
    index_path: str = Field(..., description="Path to retrieval_index.json")
    chunks_path: str = Field(..., description="Path to chunks.json")
    summaries_path: str = Field(..., description="Path to chunk_summaries.json")


class RetrievalQueryRequest(BaseModel):
    """Request for POST retrieval query."""

    query: str = Field(..., description="Retrieval query text")
    stage: str = Field(default="test_generation", description="Stage for retrieval")
    max_results: int = Field(default=8, ge=1, le=50, description="Max results to return")


class RetrievalResultItem(BaseModel):
    """Single retrieval result."""

    chunk_id: str = Field(..., description="Chunk identifier")
    file: str = Field(..., description="Source file")
    type: str = Field(..., description="Chunk type")
    symbol: str = Field(default="", description="Symbol name")
    score: float = Field(..., description="Relevance score")
    source: str = Field(..., description="deterministic or semantic_fallback")
    summary: str = Field(..., description="Chunk summary")


class RetrievalQueryResponse(BaseModel):
    """Response for POST retrieval query."""

    run_id: str = Field(..., description="Run identifier")
    query: str = Field(..., description="Query text")
    stage: str = Field(..., description="Stage")
    results: list[RetrievalResultItem] = Field(..., description="Ranked results")


# --- ContextBuilder Engine ---


class ContextBuildRequest(BaseModel):
    """Request for POST context build."""

    agent_name: str = Field(..., description="Agent name")
    task: str = Field(default="", description="Task description")
    stage: str = Field(default="test_generation", description="Stage")
    iteration: Optional[int] = Field(default=None, description="Iteration number")
    query: Optional[str] = Field(default=None, description="Retrieval query")
    max_retrieval_results: int = Field(default=8, ge=1, le=50, description="Max retrieval results")


class ContextBuildResponse(BaseModel):
    """Response for POST context build."""

    run_id: str = Field(..., description="Run identifier")
    agent_name: str = Field(..., description="Agent name")
    stage: str = Field(..., description="Stage")
    context_path: str = Field(..., description="Path to saved context bundle")
    sections: list[str] = Field(..., description="Bundle sections")


class ContextBundleItem(BaseModel):
    """Single context bundle in list."""

    filename: str = Field(..., description="Filename")
    path: str = Field(..., description="Project-relative path")


class ContextListResponse(BaseModel):
    """Response for GET context list."""

    run_id: str = Field(..., description="Run identifier")
    bundles: list[ContextBundleItem] = Field(..., description="Saved context bundles")


# --- Agent Reasoning Engine ---


class AgentInvokeRequest(BaseModel):
    """Shared request for agent invocation."""

    iteration: Optional[int] = Field(default=None, description="Iteration number")
    query: Optional[str] = Field(default=None, description="Retrieval query")
    task_override: Optional[str] = Field(default=None, description="Task override")
    max_retrieval_results: int = Field(default=8, ge=1, le=50, description="Max retrieval results")


class AgentInvokeResponse(BaseModel):
    """Response for agent invocation."""

    run_id: str = Field(..., description="Run identifier")
    agent_name: str = Field(..., description="Agent name")
    artifact_path: str = Field(..., description="Path to saved artifact")
    artifact: dict = Field(..., description="Generated artifact")


# --- Test Execution Engine ---


class ExecutionPrepareRequest(BaseModel):
    """Request for POST execution prepare."""

    iteration: int = Field(..., ge=1, description="Iteration number")


class ExecutionPrepareResponse(BaseModel):
    """Response for POST execution prepare."""

    run_id: str = Field(..., description="Run identifier")
    iteration: int = Field(..., description="Iteration number")
    status: str = Field(..., description="Status")
    workspace_path: str = Field(..., description="Path to workspace")
    tests_written: int = Field(..., description="Number of test files written")


class ExecutionRunRequest(BaseModel):
    """Request for POST execution run."""

    iteration: int = Field(..., ge=1, description="Iteration number")


class ExecutionRunResponse(BaseModel):
    """Response for POST execution run."""

    run_id: str = Field(..., description="Run identifier")
    iteration: int = Field(..., description="Iteration number")
    status: str = Field(..., description="Status")
    tests_passed: int = Field(..., description="Tests passed")
    tests_failed: int = Field(..., description="Tests failed")
    tests_errors: int = Field(..., description="Tests errors")
    execution_result_path: str = Field(..., description="Path to execution_results.json")


class ExecutionResultResponse(BaseModel):
    """Response for GET execution (latest or iteration)."""

    run_id: str = Field(..., description="Run identifier")
    iteration: Optional[int] = Field(default=None, description="Iteration number")
    status: str = Field(..., description="Status")
    tests_passed: int = Field(..., description="Tests passed")
    tests_failed: int = Field(..., description="Tests failed")
    tests_errors: int = Field(..., description="Tests errors")
    execution_result_path: Optional[str] = Field(default=None, description="Path to execution_results.json")
    execution: dict = Field(..., description="Full execution result")


# --- Orchestration Engine ---


class OrchestrateStartRequest(BaseModel):
    """Request for POST orchestrate start."""

    max_iterations: int = Field(default=3, ge=1, le=10, description="Max refinement iterations")
    start_from_stage: Optional[str] = Field(default=None, description="Stage to restart from. Skips earlier stages.")
    custom_directive: Optional[str] = Field(default=None, description="Custom instruction to include in agent prompts")


class OrchestrateStartResponse(BaseModel):
    """Response for POST orchestrate start."""

    run_id: str = Field(..., description="Run identifier")
    status: str = Field(..., description="Final status")
    final_stage: str = Field(..., description="Last stage reached")
    iterations_completed: int = Field(..., description="Iterations completed")
    completed_stages: list[str] = Field(default_factory=list, description="Stages completed")
    failed_stage: Optional[str] = Field(default=None, description="Stage that failed if status=failed")


class OrchestrateStatusResponse(BaseModel):
    """Response for GET orchestrate status."""

    run_id: str = Field(..., description="Run identifier")
    status: str = Field(..., description="Current status")
    current_iteration: int = Field(..., description="Current iteration")
    completed_stages: list[str] = Field(..., description="Stages completed")
    failed_stage: Optional[str] = Field(default=None, description="Stage that failed if any")
