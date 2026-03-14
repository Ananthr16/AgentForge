# Engine #6 — ContextBuilder Engine — Manual Testing Notes

## 1. Files Created/Updated

### Created
- `backend/app/utils/context_builder/common.py` — JSON load/save
- `backend/app/utils/context_builder/prompt_templates.py` — Agent templates (role, task, output schema)
- `backend/app/utils/context_builder/memory_injector.py` — Compact memory summary
- `backend/app/utils/context_builder/retrieval_injector.py` — Compact retrieval format
- `backend/app/utils/context_builder/task_builder.py` — Task section builder
- `backend/app/utils/context_builder/token_budget_manager.py` — Deterministic truncation
- `backend/app/utils/context_builder/context_bundle_builder.py` — Bundle orchestration
- `backend/app/utils/context_builder/__init__.py`
- `backend/app/services/context_service.py` — Context build, list, get

### Updated
- `backend/app/schemas/runs.py` — ContextBuildRequest, ContextBuildResponse, ContextListResponse
- `backend/app/api/routes/runs.py` — POST/GET context endpoints

---

## 2. How to Run Backend

```bash
cd NOVA_V2
uvicorn backend.app.main:app --host 127.0.0.1 --port 8026
```

---

## 3. Prerequisites

Before building context bundles:

1. Import repo
2. Parse repo
3. Build graph
4. Initialize run
5. Load repo artifacts into run memory
6. (Optional) Build retrieval index — required only if using `query` in context build

---

## 4. Build a Context Bundle

```bash
curl -X POST http://127.0.0.1:8026/runs/{run_id}/context/build \
  -H "Content-Type: application/json" \
  -d '{
    "agent_name": "TestGenerationAgent",
    "task": "Generate pytest tests for detected user routes",
    "stage": "test_generation",
    "iteration": 1,
    "query": "route context for POST /users",
    "max_retrieval_results": 8
  }'
```

Example response:
```json
{
  "run_id": "run_ecb40e81",
  "agent_name": "TestGenerationAgent",
  "stage": "test_generation",
  "context_path": "backend/data/runs/run_ecb40e81/context/context_TestGenerationAgent_001.json",
  "sections": ["role", "global_constraints", "memory_summary", "iteration_context", "retrieved_context", "task", "output_format"]
}
```

- Omit `query` for no retrieval (retrieved_context will be empty)
- Omit `iteration` for no iteration context
- Supported agents: RepoAnalysisAgent, TestStrategyAgent, TestGenerationAgent, FailureAnalysisAgent, RefinementAgent, RepairPlanAgent, PromptGenerationAgent

---

## 5. List Context Bundles

```bash
curl http://127.0.0.1:8026/runs/{run_id}/context
```

Example response:
```json
{
  "run_id": "run_ecb40e81",
  "bundles": [
    {"filename": "context_TestGenerationAgent_001.json", "path": "backend/data/runs/run_ecb40e81/context/context_TestGenerationAgent_001.json"},
    {"filename": "context_RepoAnalysisAgent_001.json", "path": "backend/data/runs/run_ecb40e81/context/context_RepoAnalysisAgent_001.json"}
  ]
}
```

---

## 6. Fetch One Context Bundle

```bash
curl http://127.0.0.1:8026/runs/{run_id}/context/context_TestGenerationAgent_001.json
```

Returns the full JSON context bundle.

---

## 7. Where Context Bundle Files Are Stored

| Location | Example |
|----------|---------|
| Directory | `backend/data/runs/<run_id>/context/` |
| Files | `context_<AgentName>_001.json`, `context_<AgentName>_002.json`, ... |

Numbering is deterministic per agent (001, 002, 003, ...).
