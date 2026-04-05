"""Runs API routes - unified memory and retrieval."""

import shutil
from typing import Optional

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy.orm import Session

from ...db import get_db
from ...schemas.runs import (
    AgentInvokeRequest,
    AgentInvokeResponse,
    ContextBuildRequest,
    ContextBuildResponse,
    ContextBundleItem,
    ContextListResponse,
    ExecutionPrepareRequest,
    ExecutionPrepareResponse,
    ExecutionResultResponse,
    ExecutionRunRequest,
    ExecutionRunResponse,
    IterationCreateResponse,
    IterationMemoryResponse,
    LoadArtifactsResponse,
    OrchestrateStartRequest,
    OrchestrateStartResponse,
    OrchestrateStatusResponse,
    RetrievalIndexResponse,
    RetrievalIndexSummaryResponse,
    RetrievalQueryRequest,
    RetrievalQueryResponse,
    RunInitRequest,
    RunInitResponse,
    RunMemoryResponse,
)
from ...services.memory_service import (
    create_iteration,
    get_iteration_memory,
    get_run_memory,
    init_run,
    load_repo_artifacts_into_memory,
)
from ...services.agent_service import invoke_agent
from ...services.context_service import (
    build_and_save_context,
    get_context_bundle,
    list_context_bundles,
)
from ...services.retrieval_service import (
    build_retrieval_index,
    get_retrieval_index_summary,
    query_retrieval,
)
from ...services.execution_service import (
    get_iteration_execution,
    get_latest_execution,
    prepare_execution,
    run_execution,
)
from ...config import config, to_project_relative
from ...models.run import Run
from ...services.orchestration_service import (
    get_orchestration_log,
    get_orchestration_status,
    start_orchestration,
)

router = APIRouter()


def _validate_run_id(run_id: str) -> Optional[str]:
    """Validate run_id to prevent path traversal. Returns error code or None."""
    if not run_id or not isinstance(run_id, str):
        return "run_not_found"
    if ".." in run_id or "/" in run_id or "\\" in run_id:
        return "run_not_found"
    return None


@router.post("/init", response_model=RunInitResponse)
def init_run_endpoint(
    body: RunInitRequest,
    db: Session = Depends(get_db),
):
    """
    Initialize a new run for a repository.
    Creates run directory, run_memory.json, and iteration_1.
    """
    result = init_run(body.repo_id, db)
    if result is None:
        raise HTTPException(status_code=404, detail="Repository not found")
    if "error" in result:
        raise HTTPException(
            status_code=500,
            detail=result.get("detail", "Run initialization failed"),
        )
    return result


@router.delete("/{run_id}")
def delete_run_endpoint(run_id: str, db: Session = Depends(get_db)):
    """
    Delete a run and all its artifacts.
    """
    err = _validate_run_id(run_id)
    if err:
        raise HTTPException(status_code=404, detail="Run not found")

    run_path = config.RUN_STORAGE_PATH / run_id
    if not run_path.exists() or not run_path.is_dir():
        raise HTTPException(status_code=404, detail="Run not found")

    try:
        shutil.rmtree(run_path)
    except OSError as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete run: {e}")

    run_record = db.get(Run, run_id)
    if run_record:
        db.delete(run_record)
        db.commit()

    return {"status": "deleted", "run_id": run_id}


@router.get("/{run_id}/memory", response_model=RunMemoryResponse)
def get_run_memory_endpoint(
    run_id: str,
    db: Session = Depends(get_db),
):
    """
    Get full run memory and iteration summaries.
    """
    memory = get_run_memory(run_id, db)
    if memory is None:
        raise HTTPException(status_code=404, detail="Run not found or memory missing")

    return {
        "run_id": memory.get("run_id", run_id),
        "repo_id": memory.get("repo_id", ""),
        "status": memory.get("status", ""),
        "current_iteration": memory.get("current_iteration", 0),
        "memory": memory,
    }


@router.post("/{run_id}/iterations", response_model=IterationCreateResponse)
def create_iteration_endpoint(
    run_id: str,
    db: Session = Depends(get_db),
):
    """
    Create the next iteration folder and iteration_memory.json.
    """
    result = create_iteration(run_id, db)
    if result is None:
        raise HTTPException(status_code=404, detail="Run not found")
    if "error" in result:
        raise HTTPException(
            status_code=500,
            detail=result.get("detail", "Iteration creation failed"),
        )
    return result


@router.post("/{run_id}/memory/load-repo-artifacts", response_model=LoadArtifactsResponse)
def load_repo_artifacts_endpoint(
    run_id: str,
    db: Session = Depends(get_db),
):
    """
    Load repo artifacts from backend/data/repos/<repo_id>/artifacts/
    into run memory global_context.
    """
    result = load_repo_artifacts_into_memory(run_id, db)
    if result is None:
        raise HTTPException(status_code=404, detail="Run not found")
    if "error" in result:
        err = result["error"]
        if err in ("artifacts_missing", "artifacts_empty", "no_repo"):
            raise HTTPException(
                status_code=400,
                detail=result.get("detail", "Repo artifacts missing or invalid"),
            )
        raise HTTPException(
            status_code=500,
            detail=result.get("detail", "Artifact load failed"),
        )
    return result


@router.get("/{run_id}/iterations/{iteration}/memory", response_model=IterationMemoryResponse)
def get_iteration_memory_endpoint(
    run_id: str,
    iteration: int,
    db: Session = Depends(get_db),
):
    """
    Get iteration memory for a specific iteration.
    """
    if iteration < 1:
        raise HTTPException(status_code=400, detail="Iteration must be >= 1")

    memory = get_iteration_memory(run_id, iteration, db)
    if memory is None:
        raise HTTPException(status_code=404, detail="Run or iteration not found")

    return {
        "run_id": memory.get("run_id", run_id),
        "iteration": memory.get("iteration", iteration),
        "memory": memory,
    }


# --- Retrieval Engine ---


@router.post("/{run_id}/retrieval/index", response_model=RetrievalIndexResponse)
def build_retrieval_index_endpoint(run_id: str):
    """
    Build retrieval index for a run.
    Requires run memory with loaded repo artifacts.
    """
    result = build_retrieval_index(run_id)
    if "error" in result:
        err = result["error"]
        detail = result.get("detail", "Index build failed")
        if err == "run_not_found":
            raise HTTPException(status_code=404, detail=detail)
        if err in ("memory_missing", "artifacts_missing", "no_repo", "source_missing", "index_missing"):
            raise HTTPException(status_code=400, detail=detail)
        raise HTTPException(status_code=500, detail=detail)
    return result


@router.get("/{run_id}/retrieval/index", response_model=RetrievalIndexSummaryResponse)
def get_retrieval_index_endpoint(run_id: str):
    """
    Get retrieval index summary.
    """
    result = get_retrieval_index_summary(run_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Run or retrieval index not found")
    return result


@router.post("/{run_id}/retrieval/query", response_model=RetrievalQueryResponse)
def retrieval_query_endpoint(run_id: str, body: RetrievalQueryRequest):
    """
    Execute retrieval query.
    """
    result = query_retrieval(
        run_id,
        query=body.query,
        stage=body.stage,
        max_results=body.max_results,
    )
    if "error" in result:
        err = result["error"]
        detail = result.get("detail", "Retrieval failed")
        if err == "run_not_found":
            raise HTTPException(status_code=404, detail=detail)
        if err in ("index_missing", "memory_missing"):
            raise HTTPException(status_code=400, detail=detail)
        raise HTTPException(status_code=500, detail=detail)
    return result


# --- ContextBuilder Engine ---


@router.post("/{run_id}/context/build", response_model=ContextBuildResponse)
def build_context_endpoint(run_id: str, body: ContextBuildRequest):
    """
    Build and save a context bundle.
    """
    result = build_and_save_context(
        run_id,
        agent_name=body.agent_name,
        task=body.task or None,
        stage=body.stage,
        iteration=body.iteration,
        query=body.query,
        max_retrieval_results=body.max_retrieval_results,
    )
    if "error" in result:
        err = result["error"]
        detail = result.get("detail", "Context build failed")
        if err == "run_not_found":
            raise HTTPException(status_code=404, detail=detail)
        if err in ("memory_missing", "iteration_not_found", "retrieval_failed", "unsupported_agent", "invalid_iteration"):
            raise HTTPException(status_code=400, detail=detail)
        raise HTTPException(status_code=500, detail=detail)
    return result


@router.get("/{run_id}/context", response_model=ContextListResponse)
def list_context_endpoint(run_id: str):
    """
    List saved context bundles for a run.
    """
    bundles = list_context_bundles(run_id)
    if bundles is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return {"run_id": run_id, "bundles": bundles}


@router.get("/{run_id}/context/{context_file}")
def get_context_endpoint(run_id: str, context_file: str):
    """
    Get a specific saved context bundle.
    """
    bundle = get_context_bundle(run_id, context_file)
    if bundle is None:
        raise HTTPException(status_code=404, detail="Context bundle not found")
    return bundle


# --- Agent Reasoning Engine ---


def _agent_endpoint(agent_name: str):
    """Factory for agent endpoints."""

    def handler(run_id: str, body: AgentInvokeRequest = None):
        req = body or AgentInvokeRequest()
        result = invoke_agent(
            run_id,
            agent_name=agent_name,
            iteration=req.iteration,
            query=req.query,
            task_override=req.task_override,
            max_retrieval_results=req.max_retrieval_results,
        )
        if "error" in result:
            err = result["error"]
            detail = result.get("detail", "Agent invocation failed")
            if err == "run_not_found":
                raise HTTPException(status_code=404, detail=detail)
            if err in ("iteration_not_found", "iteration_required"):
                raise HTTPException(status_code=404, detail=detail)
            if err in ("memory_missing", "retrieval_failed", "unsupported_agent", "invalid_iteration"):
                raise HTTPException(status_code=400, detail=detail)
            raise HTTPException(status_code=500, detail=detail)
        return {
            "run_id": run_id,
            "agent_name": agent_name,
            "artifact_path": result["artifact_path"],
            "artifact": result["artifact"],
        }

    return handler


@router.post("/{run_id}/agents/repo-analysis", response_model=AgentInvokeResponse)
def repo_analysis_endpoint(run_id: str, body: Optional[AgentInvokeRequest] = Body(default=None)):
    """Invoke RepoAnalysisAgent."""
    return _agent_endpoint("RepoAnalysisAgent")(run_id, body or AgentInvokeRequest())


@router.post("/{run_id}/agents/test-strategy", response_model=AgentInvokeResponse)
def test_strategy_endpoint(run_id: str, body: Optional[AgentInvokeRequest] = Body(default=None)):
    """Invoke TestStrategyAgent."""
    return _agent_endpoint("TestStrategyAgent")(run_id, body or AgentInvokeRequest())


@router.post("/{run_id}/agents/test-generation", response_model=AgentInvokeResponse)
def test_generation_endpoint(run_id: str, body: Optional[AgentInvokeRequest] = Body(default=None)):
    """Invoke TestGenerationAgent."""
    return _agent_endpoint("TestGenerationAgent")(run_id, body or AgentInvokeRequest())


@router.post("/{run_id}/agents/failure-analysis", response_model=AgentInvokeResponse)
def failure_analysis_endpoint(run_id: str, body: Optional[AgentInvokeRequest] = Body(default=None)):
    """Invoke FailureAnalysisAgent."""
    return _agent_endpoint("FailureAnalysisAgent")(run_id, body or AgentInvokeRequest())


@router.post("/{run_id}/agents/refinement", response_model=AgentInvokeResponse)
def refinement_endpoint(run_id: str, body: Optional[AgentInvokeRequest] = Body(default=None)):
    """Invoke RefinementAgent."""
    return _agent_endpoint("RefinementAgent")(run_id, body or AgentInvokeRequest())


@router.post("/{run_id}/agents/repair-plan", response_model=AgentInvokeResponse)
def repair_plan_endpoint(run_id: str, body: Optional[AgentInvokeRequest] = Body(default=None)):
    """Invoke RepairPlanAgent."""
    return _agent_endpoint("RepairPlanAgent")(run_id, body or AgentInvokeRequest())


@router.post("/{run_id}/agents/prompt-generation", response_model=AgentInvokeResponse)
def prompt_generation_endpoint(run_id: str, body: Optional[AgentInvokeRequest] = Body(default=None)):
    """Invoke PromptGenerationAgent."""
    return _agent_endpoint("PromptGenerationAgent")(run_id, body or AgentInvokeRequest())


# --- Test Execution Engine ---


@router.post("/{run_id}/execution/prepare", response_model=ExecutionPrepareResponse)
def execution_prepare_endpoint(run_id: str, body: ExecutionPrepareRequest):
    """
    Prepare execution workspace: copy repo, write generated tests.
    """
    result = prepare_execution(run_id, body.iteration)
    if "error" in result:
        err = result["error"]
        detail = result.get("detail", "Prepare failed")
        if err in ("run_not_found", "iteration_not_found", "repo_missing", "repo_source_missing", "generated_tests_missing"):
            raise HTTPException(status_code=404, detail=detail)
        if err in ("malformed_generated_tests", "invalid_generated_tests"):
            raise HTTPException(status_code=400, detail=detail)
        raise HTTPException(status_code=500, detail=detail)
    return result


@router.post("/{run_id}/execution/run", response_model=ExecutionRunResponse)
def execution_run_endpoint(run_id: str, body: ExecutionRunRequest):
    """
    Run pytest in workspace, save results, update iteration memory.
    """
    result = run_execution(run_id, body.iteration)
    if "error" in result:
        err = result["error"]
        detail = result.get("detail", "Execution failed")
        if err in ("run_not_found", "iteration_not_found", "workspace_missing", "repo_missing", "repo_source_missing", "generated_tests_missing"):
            raise HTTPException(status_code=404, detail=detail)
        if err in ("malformed_generated_tests", "invalid_generated_tests"):
            raise HTTPException(status_code=400, detail=detail)
        raise HTTPException(status_code=500, detail=detail)
    return result


@router.get("/{run_id}/execution/latest", response_model=ExecutionResultResponse)
def execution_latest_endpoint(run_id: str):
    """
    Get latest execution summary for a run.
    """
    execution = get_latest_execution(run_id)
    if execution is None:
        raise HTTPException(status_code=404, detail="No execution found for this run")
    iter_num = execution.get("iteration")
    if iter_num:
        result_path = to_project_relative(config.RUN_STORAGE_PATH / run_id / "iterations" / f"iteration_{iter_num}" / "execution_results.json")
    else:
        result_path = None
    return {
        "run_id": execution.get("run_id", run_id),
        "iteration": iter_num,
        "status": execution.get("status", ""),
        "tests_passed": execution.get("tests_passed", 0),
        "tests_failed": execution.get("tests_failed", 0),
        "tests_errors": execution.get("tests_errors", 0),
        "execution_result_path": result_path,
        "execution": execution,
    }


@router.get("/{run_id}/iterations/{iteration}/execution", response_model=ExecutionResultResponse)
def execution_iteration_endpoint(run_id: str, iteration: int):
    """
    Get execution results for a specific iteration.
    """
    if iteration < 1:
        raise HTTPException(status_code=400, detail="Iteration must be >= 1")
    execution = get_iteration_execution(run_id, iteration)
    if execution is None:
        raise HTTPException(status_code=404, detail="Execution not found for this iteration")
    return {
        "run_id": execution.get("run_id", run_id),
        "iteration": execution.get("iteration", iteration),
        "status": execution.get("status", ""),
        "tests_passed": execution.get("tests_passed", 0),
        "tests_failed": execution.get("tests_failed", 0),
        "tests_errors": execution.get("tests_errors", 0),
        "execution_result_path": to_project_relative(config.RUN_STORAGE_PATH / run_id / "iterations" / f"iteration_{iteration}" / "execution_results.json"),
        "execution": execution,
    }


# --- Orchestration Engine ---


@router.post("/{run_id}/orchestrate/start", response_model=OrchestrateStartResponse)
def orchestrate_start_endpoint(
    run_id: str,
    body: OrchestrateStartRequest,
    db: Session = Depends(get_db),
):
    """
    Start the full orchestration pipeline synchronously.
    """
    result = start_orchestration(
        run_id,
        body.max_iterations,
        db,
        start_from_stage=body.start_from_stage,
        custom_directive=body.custom_directive,
    )
    if "error" in result:
        err = result.get("error")
        detail = result.get("detail", "Orchestration failed")
        if err == "run_not_found":
            raise HTTPException(status_code=404, detail=detail)
        if err in ("invalid_max_iterations", "invalid_start_from_stage"):
            raise HTTPException(status_code=400, detail=detail)
        # Prerequisite failures on first stage -> 400
        if result.get("status") == "failed" and result.get("failed_stage") == "loading_repo_artifacts":
            if err in ("artifacts_missing", "artifacts_empty", "no_repo"):
                raise HTTPException(status_code=400, detail=detail)
        raise HTTPException(status_code=500, detail=detail)
    return result


@router.get("/{run_id}/orchestrate/status", response_model=OrchestrateStatusResponse)
def orchestrate_status_endpoint(run_id: str, db: Session = Depends(get_db)):
    """
    Get orchestration status summary.
    """
    status = get_orchestration_status(run_id, db)
    if status is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return status


@router.get("/{run_id}/orchestrate/log")
def orchestrate_log_endpoint(run_id: str):
    """
    Get orchestration log entries.
    """
    entries = get_orchestration_log(run_id)
    if entries is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return {"run_id": run_id, "entries": entries}
