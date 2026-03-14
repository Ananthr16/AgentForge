# Engine #8 — Test Execution Engine — Manual Testing Notes

## 1. Files Created/Updated

### Created
- `backend/app/utils/execution_engine/__init__.py`
- `backend/app/utils/execution_engine/common.py` — path helpers, project-relative conversion
- `backend/app/utils/execution_engine/workspace_manager.py` — create/rebuild workspace
- `backend/app/utils/execution_engine/test_writer.py` — write generated tests into workspace
- `backend/app/utils/execution_engine/dependency_installer.py` — pip install -r requirements.txt
- `backend/app/utils/execution_engine/pytest_runner.py` — run pytest, capture stdout/stderr
- `backend/app/utils/execution_engine/result_parser.py` — parse pytest output into structured JSON
- `backend/app/services/execution_service.py` — orchestration: prepare, run, get latest/iteration

### Updated
- `backend/app/schemas/runs.py` — ExecutionPrepareRequest/Response, ExecutionRunRequest/Response, ExecutionResultResponse
- `backend/app/api/routes/runs.py` — 4 new endpoints for execution

---

## 2. How to Run Backend

```bash
cd /path/to/NOVA_V2
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

---

## 3. Prerequisites for Execution

Before calling execution endpoints, ensure:

1. **Import repo** — `POST /repos/import` with zip
2. **Parse repo** — `POST /repos/{repo_id}/parse`
3. **Build graph** — `POST /repos/{repo_id}/graph`
4. **Initialize run** — `POST /runs/init` with `{"repo_id": "..."}`
5. **Load repo artifacts** — `POST /runs/{run_id}/memory/load-repo-artifacts`
6. **Build retrieval index** — `POST /runs/{run_id}/retrieval/index`
7. **Generate tests** — `POST /runs/{run_id}/agents/test-generation` (produces `generated_tests.json`)

---

## 4. Call Execution Prepare with curl

```bash
curl -X POST "http://localhost:8000/runs/{run_id}/execution/prepare" \
  -H "Content-Type: application/json" \
  -d '{"iteration": 1}'
```

Example response:
```json
{
  "run_id": "run_ecb40e81",
  "iteration": 1,
  "status": "workspace_prepared",
  "workspace_path": "backend/data/runs/run_ecb40e81/execution/workspace",
  "tests_written": 1
}
```

---

## 5. Call Execution Run with curl

```bash
curl -X POST "http://localhost:8000/runs/{run_id}/execution/run" \
  -H "Content-Type: application/json" \
  -d '{"iteration": 1}'
```

Example response:
```json
{
  "run_id": "run_ecb40e81",
  "iteration": 1,
  "status": "executed",
  "tests_passed": 0,
  "tests_failed": 0,
  "tests_errors": 1,
  "execution_result_path": "backend/data/runs/run_ecb40e81/iterations/iteration_1/execution_results.json"
}
```

### Get Latest Execution
```bash
curl "http://localhost:8000/runs/{run_id}/execution/latest"
```

### Get Iteration Execution
```bash
curl "http://localhost:8000/runs/{run_id}/iterations/1/execution"
```

---

## 6. Where Workspace and Execution Artifacts Are Stored

| Path | Description |
|------|-------------|
| `backend/data/runs/<run_id>/execution/workspace/` | Copy of repo source + generated tests |
| `backend/data/runs/<run_id>/execution/latest_execution.json` | Latest execution summary |
| `backend/data/runs/<run_id>/execution/latest_pytest_output.log` | Raw pytest stdout/stderr |
| `backend/data/runs/<run_id>/iterations/iteration_<n>/execution_results.json` | Per-iteration execution results |
| `backend/data/runs/<run_id>/iterations/iteration_<n>/pytest_output.log` | Per-iteration raw pytest output |

---

## 7. Assumptions About Dependency Installation

- If `requirements.txt` exists in the workspace root (after copying repo), `pip install -r requirements.txt` is run.
- If it does not exist, installation is skipped.
- Installation runs with a 120-second timeout.
- If installation fails, execution continues; the failure is recorded in `dependency_install` in the execution results.
- Uses the system `pip` (or active venv); no dedicated venv is created per workspace.
