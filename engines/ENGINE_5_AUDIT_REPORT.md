# Engine #5 — Retrieval Engine — Audit Report

**Date:** 2026-03-13  
**Scope:** Verify correctness, determinism, modularity, and stability of the Retrieval Engine.

---

## 1. Route/API Verification

**Status: PASS**

All required retrieval routes exist and are correctly wired:

| Route | Method | Status |
|-------|--------|--------|
| POST /runs/{run_id}/retrieval/index | POST | ✓ |
| GET /runs/{run_id}/retrieval/index | GET | ✓ |
| POST /runs/{run_id}/retrieval/query | POST | ✓ |

Earlier routes remain functional:

| Route | Status |
|-------|--------|
| GET / | ✓ |
| GET /health | ✓ |
| POST /repos/import | ✓ |
| POST /repos/{repo_id}/parse | ✓ |
| POST /repos/{repo_id}/graph | ✓ |
| POST /runs/init | ✓ |
| POST /runs/{run_id}/memory/load-repo-artifacts | ✓ |

Router imports are clean. No existing endpoints were broken.

---

## 2. Run/Memory Validation

**Status: PASS**

Retrieval service:

- ✓ Verifies run exists (run_path.exists())
- ✓ Loads run_memory.json via load_run_memory
- ✓ Verifies required repo artifacts in global_context:
  - route_inventory, schema_inventory, service_inventory
  - model_inventory, auth_summary, database_summary, repo_graph
- ✓ Returns clear 400 when artifacts are missing

---

## 3. Repo Source Resolution

**Status: PASS**

- ✓ Resolves source from repo_metadata.source_path (if exists) or default `backend/data/repos/<repo_id>/source`
- ✓ No backend/backend duplication
- ✓ No absolute path leakage in API responses (paths are project-relative: `backend/data/runs/...`)

---

## 4. Retrieval Storage Verification

**Status: PASS**

Indexing creates `backend/data/runs/<run_id>/retrieval/` with:

- ✓ chunks.json
- ✓ chunk_summaries.json
- ✓ retrieval_index.json

- ✓ Files are valid JSON
- ✓ Paths returned by API are project-relative
- ✓ Indexing does not overwrite unrelated run artifacts (writes only to retrieval/ subdir)

---

## 5. Chunk Generation Quality

**Status: PASS**

Chunker creates chunks for:

- ✓ route_handler
- ✓ schema_definition
- ✓ service_function
- ✓ model_definition
- ✓ auth_dependency
- ✓ database_setup
- ✓ file_summary
- utility_function: Optional; not implemented (file_summary covers remaining files)

Chunks include: chunk_id, file, type, symbol, summary, text, tags, linked_entities.

Chunk text contains useful code context (extracted def/class blocks or file preview).

---

## 6. Chunk ID Stability

**Status: PASS** (fix applied)

- ✓ Chunk IDs use pattern `chunk_<increment>`
- ✓ **Fix applied:** Inputs (routes, schemas, services, models, auth_files, db_files, python_files) are now sorted before processing to ensure deterministic chunk order and stable IDs across indexing runs

---

## 7. Chunk Summary Quality

**Status: PASS**

Summaries are deterministic and short:

- "GET / route handler for root"
- "Pydantic schema UserCreate"
- "Service function create_user in user_service"
- "Database setup in db.py"

---

## 8. Deterministic Retrieval Quality

**Status: PASS** (fix applied)

- ✓ Uses route_inventory, repo_graph, chunk metadata
- ✓ Route+method match → route_handler
- ✓ Same-file chunks for matched routes
- ✓ Graph edges → linked schema/service/model/auth/database
- ✓ Stage-based: test_generation includes auth/database when routes exist
- ✓ Results labeled `"source": "deterministic"`
- ✓ **Fix applied:** Sorted iteration over by_route keys and target_ids for stable ordering

---

## 9. Semantic Fallback Retrieval Quality

**Status: PASS**

- ✓ Token overlap scoring (query, summary, text, tags, file, symbol)
- ✓ Scoring is deterministic (no randomness)
- ✓ Results labeled `"source": "semantic_fallback"`
- ✓ Sort by (-score, chunk_id) for stable ranking

---

## 10. Hybrid Ranking Quality

**Status: PASS**

- ✓ Deterministic results first
- ✓ Semantic fallback fills remaining slots
- ✓ Deduplicate by chunk_id
- ✓ Sorted by (-score, chunk_id)

---

## 11. Query Builder Verification

**Status: PASS**

- ✓ Extracts tokens, route, method, stage
- ✓ "route context for POST /users" → method=POST, route=/users
- ✓ Parsing is deterministic and safe (regex-based)

---

## 12. Index Metadata Verification

**Status: PASS**

retrieval_index.json includes:

- ✓ run_id
- ✓ chunk_count
- ✓ chunk_types (sorted for determinism)

Counts match chunks.json.

---

## 13. Module Boundary Check

**Status: PASS**

Logic is modular:

| Module | Responsibility |
|--------|----------------|
| chunker.py | Chunk generation |
| chunk_summary.py | Summary generation |
| deterministic_retriever.py | Graph/inventory retrieval |
| semantic_retriever.py | Token-scoring fallback |
| hybrid_ranker.py | Merge and rank |
| retrieval_query_builder.py | Query parsing |
| index_store.py | Save/load artifacts |
| retrieval_service.py | Orchestration |

Route handlers are thin; retrieval_service orchestrates; utility modules contain logic.

---

## 14. Failure Tolerance Check

**Status: PASS**

- ✓ File read failure → _read_file returns None, chunker skips (logs warning)
- ✓ Repo source missing → clear 400 "Repo source path not found"
- ✓ Indexing continues when individual files fail; aborts only when no chunks produced

---

## 15. Determinism Check

**Status: PASS** (fixes applied)

- ✓ Identical repository → identical chunk order (inputs sorted)
- ✓ Identical query → identical result ordering (sorted iteration)
- ✓ Deterministic chunk IDs
- ✓ Deterministic ranking

---

## 16. Future-Engine Leakage Check

**Status: PASS**

Engine #5 does **not** implement:

- Embeddings
- Bedrock
- Nova calls
- Context builder logic
- Orchestration logic (beyond retrieval coordination)
- Test execution

---

## 17. Manual Testability

**Status: PASS**

End-to-end flow works:

1. Import repo
2. Parse repo
3. Build graph
4. Initialize run
5. Load repo artifacts
6. Build retrieval index
7. Run retrieval query

API responses match documentation.

---

## Fixes Applied

| Item | Change |
|------|--------|
| Chunk ID stability | Sorted routes, schemas, services, models, auth_files, db_files, python_files before chunking |
| Deterministic retrieval | Sorted iteration over idx["by_route"].items() and target_ids in graph-based retrieval |

---

## Summary

Engine #5 (Retrieval Engine) is correctly implemented, deterministic, modular, and stable. Two determinism fixes were applied. No future-engine leakage detected.
