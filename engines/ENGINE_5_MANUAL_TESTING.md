# Engine #5 — Retrieval Engine — Manual Testing Notes

## 1. Files Created/Updated

### Created
- `backend/app/utils/retrieval_engine/common.py` — JSON load/save, tokenize
- `backend/app/utils/retrieval_engine/chunker.py` — Chunk Python files from inventories
- `backend/app/utils/retrieval_engine/chunk_summary.py` — Deterministic summaries
- `backend/app/utils/retrieval_engine/retrieval_query_builder.py` — Parse query (route, method, tokens)
- `backend/app/utils/retrieval_engine/deterministic_retriever.py` — Graph/inventory-based retrieval
- `backend/app/utils/retrieval_engine/semantic_retriever.py` — Text-scoring fallback (no embeddings)
- `backend/app/utils/retrieval_engine/hybrid_ranker.py` — Merge deterministic + semantic
- `backend/app/utils/retrieval_engine/index_store.py` — Save/load retrieval artifacts
- `backend/app/utils/retrieval_engine/__init__.py`
- `backend/app/services/retrieval_service.py` — Orchestration

### Updated
- `backend/app/schemas/runs.py` — RetrievalIndexResponse, RetrievalQueryRequest, RetrievalQueryResponse
- `backend/app/api/routes/runs.py` — POST/GET retrieval/index, POST retrieval/query

---

## 2. How to Run Backend

```bash
cd NOVA_V2
uvicorn backend.app.main:app --host 127.0.0.1 --port 8026
```

---

## 3. Create Run and Load Repo Artifacts First

```bash
# 1. Import repo (if not already)
curl -X POST http://127.0.0.1:8026/repos/import -H "Content-Type: application/json" \
  -d '{"source_path": "/path/to/your/repo"}'

# 2. Parse repo
curl -X POST http://127.0.0.1:8026/repos/{repo_id}/parse

# 3. Build graph
curl -X POST http://127.0.0.1:8026/repos/{repo_id}/graph

# 4. Initialize run
curl -X POST http://127.0.0.1:8026/runs/init -H "Content-Type: application/json" \
  -d '{"repo_id": "repo_6e5d74c4"}'

# 5. Load repo artifacts into run memory
curl -X POST http://127.0.0.1:8026/runs/{run_id}/memory/load-repo-artifacts
```

---

## 4. Build Retrieval Index

```bash
curl -X POST http://127.0.0.1:8026/runs/{run_id}/retrieval/index
```

Example response:
```json
{
  "run_id": "run_ecb40e81",
  "status": "indexed",
  "chunk_count": 1,
  "index_path": "backend/data/runs/run_ecb40e81/retrieval/retrieval_index.json"
}
```

---

## 5. Query Retrieval

```bash
curl -X POST http://127.0.0.1:8026/runs/{run_id}/retrieval/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "route context for POST /users",
    "stage": "test_generation",
    "max_results": 8
  }'
```

Example response:
```json
{
  "run_id": "run_ecb40e81",
  "query": "route context for GET /",
  "stage": "test_generation",
  "results": [
    {
      "chunk_id": "chunk_001",
      "file": "main.py",
      "type": "route_handler",
      "symbol": "root",
      "score": 1.0,
      "source": "deterministic",
      "summary": "GET / route handler for root"
    }
  ]
}
```

---

## 6. Where Artifacts Are Stored

| File | Path |
|------|------|
| chunks.json | `backend/data/runs/<run_id>/retrieval/chunks.json` |
| chunk_summaries.json | `backend/data/runs/<run_id>/retrieval/chunk_summaries.json` |
| retrieval_index.json | `backend/data/runs/<run_id>/retrieval/retrieval_index.json` |

---

## 7. GET Index Summary

```bash
curl http://127.0.0.1:8026/runs/{run_id}/retrieval/index
```

Example response:
```json
{
  "run_id": "run_ecb40e81",
  "chunk_count": 1,
  "chunk_types": {"route_handler": 1},
  "index_path": "backend/data/runs/run_ecb40e81/retrieval/retrieval_index.json",
  "chunks_path": "backend/data/runs/run_ecb40e81/retrieval/chunks.json",
  "summaries_path": "backend/data/runs/run_ecb40e81/retrieval/chunk_summaries.json"
}
```

---

## 8. Error Handling

| Scenario | HTTP | Detail |
|----------|------|--------|
| Run not found | 404 | Run not found |
| Retrieval index not found | 404 | Run or retrieval index not found |
| Index before load artifacts | 400 | Run memory missing required repo artifacts... |
| Query before indexing | 400 | Retrieval index not found. Build index first. |
