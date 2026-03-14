# AgentForge Backend Pipeline — Full Audit Report

**Date:** 2026-03-13  
**Scope:** Complete backend pipeline across engines 1–9. No frontend. Stabilization only.

---

## 1. End-to-End Flow Verification

**Status: PASS**

The following flow works as a coherent backend sequence:

| Step | Engine | Endpoint / Action |
|------|--------|-------------------|
| 1 | Repository Intake | POST /repos/import |
| 2 | Repository Parsing | POST /repos/{id}/parse |
| 3 | Knowledge Graph | POST /repos/{id}/graph |
| 4 | Unified Memory | POST /runs/init |
| 5 | Memory | POST /runs/{id}/memory/load-repo-artifacts |
| 6 | Retrieval | POST /runs/{id}/retrieval/index |
| 7 | ContextBuilder | POST /runs/{id}/context/build |
| 8 | Agent Reasoning | POST /runs/{id}/agents/{agent} |
| 9 | Test Execution | POST /runs/{id}/execution/prepare, POST /runs/{id}/execution/run |
| 10 | Orchestration | POST /runs/{id}/orchestrate/start |
| 11 | Status/Logs | GET /runs/{id}/orchestrate/status, GET /runs/{id}/orchestrate/log |

**Note:** Orchestration runs steps 5–11 internally. Prerequisites (import, parse, graph, init) must be done before orchestrate/start. No broken transitions between engines.

---

## 2. Artifact Chain Consistency

**Status: PASS**

| Artifact | Producer | Consumer | Status |
|----------|----------|----------|--------|
| Repo artifacts | Parsing, Graph | memory_service.load_repo_artifacts | ✓ |
| Repo graph | Graph engine | Retrieval chunker | ✓ |
| Retrieval index | Retrieval | ContextBuilder (query_retrieval) | ✓ |
| Context bundle | ContextBuilder | Agent Reasoning | ✓ |
| generated_tests.json | TestGenerationAgent | Execution engine | ✓ |
| execution_results.json | Execution engine | FailureAnalysisAgent (iteration_memory) | ✓ |
| refinement_decision.json | RefinementAgent | Orchestration iteration_controller | ✓ |

Artifact filenames and paths are consistent. Schemas align across engines.

---

## 3. Path Consistency

**Status: PASS** (after fixes)

- ✓ Added `to_project_relative()` in config.py for shared path conversion
- ✓ run_memory_manager: iteration path uses `to_project_relative(run_path / ...)`
- ✓ memory_service: run_memory_path, iteration path use `to_project_relative`
- ✓ runs.py: execution_result_path uses `to_project_relative`
- ✓ base_agent: artifact_path uses `to_project_relative`
- ✓ context_service: context paths use `to_project_relative`
- ✓ retrieval_service: index/chunks/summaries paths use `to_project_relative`
- ✓ execution_engine: already used project-relative paths
- ✓ No backend/backend duplication
- ✓ API responses use project-relative paths (respect config overrides)

---

## 4. Memory Consistency

**Status: PASS**

- ✓ run_memory.json: coherent across stages; status and current_iteration updated
- ✓ iteration_memory.json: coherent across iterations; execution_results, refinement_decision updated
- ✓ create_iteration updates both Run DB and run_memory
- ✓ sync_run_memory_stage updates run_memory.status only
- ✓ current_iteration kept in sync between DB and run_memory

---

## 5. Determinism Check

**Status: PASS**

- ✓ Artifact filenames: fixed (repo_analysis.json, generated_tests.json, etc.)
- ✓ Chunk ordering: sorted in chunker
- ✓ Retrieval result ordering: merge_and_rank sorts by (-score, chunk_id)
- ✓ Context bundle ordering: deterministic sections
- ✓ Agent artifact JSON: normalize_artifact uses OUTPUT_SCHEMA_KEYS order
- ✓ Orchestration stage order: STAGES_INITIAL, STAGES_ITERATION_LOOP, STAGES_FINAL
- ✓ Iteration numbering: sequential 1, 2, 3, …
- ✓ Log ordering: append-only

---

## 6. Error Boundary Check

**Status: PASS**

- ✓ Bedrock failure: returns model_failed; no silent corruption of run state
- ✓ Pytest failures (exit_code 1): recorded as execution evidence, not 500
- ✓ Malformed generated_tests.json: 400 with clear error
- ✓ Orchestration stage failure: stops run, sets status=failed, records failed_stage
- ✓ Stage failures do not cascade silently

---

## 7. Orchestration Integration

**Status: PASS**

- ✓ Uses service-layer functions (no internal HTTP)
- ✓ stage_scheduler maps each stage to correct service
- ✓ Iteration loop: create_iteration → STAGES_ITERATION_LOOP
- ✓ failed_stage recorded on error
- ✓ completed status only when final stages succeed
- ✓ iteration_required check uses refinement_decision from iteration memory

---

## 8. Bedrock Readiness

**Status: PASS**

- ✓ Env/config: BEDROCK_REGION, NOVA_TEXT_MODEL_ID from .env
- ✓ Region/model: used by bedrock client
- ✓ Bedrock wrapper: get_bedrock_runtime_client, invoke_model
- ✓ Prompt assembly: _assemble_prompt from ContextBundle
- ✓ Response parsing: parse_json_output handles JSON extraction

**Note:** Live Bedrock requires valid AWS credentials. If unavailable, agent stages fail with clear errors. No redesign needed.

---

## 9. Security/Safety Check

**Status: PASS**

- ✓ No credential leakage in logs (only BEDROCK_REGION, NOVA_TEXT_MODEL_ID logged at startup)
- ✓ Path traversal: validate_run_id rejects "..", "/", "\\"; test_writer uses relative_to
- ✓ Subprocess: pytest and pip use list args, no shell
- ✓ Workspace isolation: under run directory
- ✓ ZIP extraction: extract_zip_safely blocks symlinks and path escape

**Recommendation:** Ensure .env is in .gitignore if the project is versioned. Do not commit AWS credentials.

---

## 10. Backend Demo Readiness

**Status: PASS**

- ✓ Full pipeline reproducible via API (orchestrate/start after prerequisites)
- ✓ Artifacts: JSON in runs/{id}/artifacts/, iterations/, retrieval/, context/, execution/
- ✓ Logs: GET /runs/{id}/orchestrate/log
- ✓ Run state: GET /runs/{id}/orchestrate/status, GET /runs/{id}/memory
- ✓ Failure modes: failed_stage, error, detail in responses

---

## Fixes Applied

| # | Issue | Fix |
|---|-------|-----|
| 1 | Hardcoded "backend/data/..." paths in API responses | Added config.to_project_relative(); updated run_memory_manager, memory_service, runs.py, base_agent, context_service, retrieval_service to use it |
| 2 | run_memory iteration path | Use to_project_relative(run_path / "iterations" / ...) |
| 3 | memory_service init_run, create_iteration paths | Use to_project_relative |
| 4 | execution_result_path in runs.py | Use to_project_relative with config.RUN_STORAGE_PATH |
| 5 | base_agent artifact_path | Use to_project_relative |
| 6 | context_service context paths | Use to_project_relative |
| 7 | retrieval_service index/chunks/summaries paths | Use to_project_relative |
| 8 | execution_engine common | Use config.to_project_relative for consistency |

---

**Audit complete.** Backend pipeline is coherent, deterministic, and integration-stable.
