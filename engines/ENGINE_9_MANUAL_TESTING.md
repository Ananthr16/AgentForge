# Engine #9 — Orchestration Engine — Manual Testing Notes

## 1. Files Created/Updated

### Created
- `backend/app/utils/orchestrator/__init__.py`
- `backend/app/utils/orchestrator/common.py` — stage names, status constants, path helpers
- `backend/app/utils/orchestrator/log_store.py` — orchestration log load/append
- `backend/app/utils/orchestrator/run_manager.py` — update Run status/iteration in DB and run_memory
- `backend/app/utils/orchestrator/agent_invoker.py` — thin wrapper for agent invocation
- `backend/app/utils/orchestrator/iteration_controller.py` — refinement decision check, create iteration
- `backend/app/utils/orchestrator/stage_scheduler.py` — map stages to service calls
- `backend/app/utils/orchestrator/pipeline_controller.py` — main pipeline loop with iteration
- `backend/app/services/orchestration_service.py` — orchestration coordination

### Updated
- `backend/app/schemas/runs.py` — OrchestrateStartRequest, OrchestrateStartResponse, OrchestrateStatusResponse
- `backend/app/api/routes/runs.py` — 3 new orchestration endpoints

---

## 2. How to Run Backend

```bash
cd /path/to/NOVA_V2
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

---

## 3. Prerequisites for Orchestration

Before starting orchestration, ensure:

1. **Import repo** — `POST /repos/import` with zip
2. **Parse repo** — `POST /repos/{repo_id}/parse`
3. **Build graph** — `POST /repos/{repo_id}/graph`
4. **Initialize run** — `POST /runs/init` with `{"repo_id": "..."}`

The orchestration pipeline will then:

- Load repo artifacts into run memory
- Build retrieval index
- Run repo analysis, test strategy, test generation
- Prepare and run execution
- Run failure analysis and refinement
- Optionally loop (create iteration, repeat) if refinement says `iteration_required`
- Run repair plan and prompt generation

---

## 4. Start Orchestration with curl

```bash
curl -X POST "http://localhost:8000/runs/{run_id}/orchestrate/start" \
  -H "Content-Type: application/json" \
  -d '{"max_iterations": 3}'
```

Example response (success):
```json
{
  "run_id": "run_ecb40e81",
  "status": "completed",
  "final_stage": "completed",
  "iterations_completed": 2,
  "completed_stages": ["loading_repo_artifacts", "building_retrieval_index", ...],
  "failed_stage": null
}
```

Example response (failure):
```json
{
  "run_id": "run_ecb40e81",
  "status": "failed",
  "final_stage": "repo_analysis",
  "failed_stage": "repo_analysis",
  "iterations_completed": 1,
  "completed_stages": ["loading_repo_artifacts", "building_retrieval_index"]
}
```

---

## 5. Inspect Orchestration Status/Log

### Get status
```bash
curl "http://localhost:8000/runs/{run_id}/orchestrate/status"
```

Example response:
```json
{
  "run_id": "run_ecb40e81",
  "status": "execution_run",
  "current_iteration": 2,
  "completed_stages": ["loading_repo_artifacts", "building_retrieval_index", "repo_analysis", ...],
  "failed_stage": null
}
```

### Get log
```bash
curl "http://localhost:8000/runs/{run_id}/orchestrate/log"
```

Example response:
```json
{
  "run_id": "run_ecb40e81",
  "entries": [
    {"stage": "loading_repo_artifacts", "iteration": 1, "status": "completed", "started_at": "...", "ended_at": "...", "message": ""},
    {"stage": "building_retrieval_index", "iteration": 1, "status": "completed", ...},
    ...
  ]
}
```

---

## 6. Assumptions About Synchronous Execution

- Orchestration runs **synchronously** in the request handler. The HTTP request blocks until the pipeline completes or fails.
- No background workers or async tasks. Long runs may hit HTTP timeouts.
- Run status is updated after each stage. If the process is killed, the last completed stage is in the DB and log.
- Bedrock/Nova must be configured for agent stages (repo_analysis, test_strategy, etc.). If not, those stages will fail.

---

## 7. How Iteration Looping Is Controlled

- **Default**: `max_iterations = 3`
- **Loop condition**: After `refinement` stage, if `refinement_decision.iteration_required == true` AND `current_iteration < max_iterations`:
  - Create next iteration via `create_iteration`
  - Loop back to: test_strategy, test_generation, execution_prepare, execution_run, failure_analysis, refinement
- **Stop when**:
  - `iteration_required == false`, or
  - `current_iteration >= max_iterations`, or
  - Refinement output is missing/malformed (conservative: stop)

---

## 8. Storage Layout

- `backend/data/runs/<run_id>/orchestration/orchestration_log.json` — structured log entries
