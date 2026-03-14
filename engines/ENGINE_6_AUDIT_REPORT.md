# Engine #6 — ContextBuilder Engine — Audit Report

**Date:** 2026-03-13  
**Scope:** Verify correctness, determinism, and stability of the ContextBuilder Engine.

---

## 1. Route/API Verification

**Status: PASS**

All required context routes exist and are correctly wired:

| Route | Method | Status |
|-------|--------|--------|
| POST /runs/{run_id}/context/build | POST | ✓ |
| GET /runs/{run_id}/context | GET | ✓ |
| GET /runs/{run_id}/context/{context_file} | GET | ✓ |

Earlier routes remain functional:

| Route | Status |
|-------|--------|
| POST /runs/init | ✓ |
| POST /runs/{run_id}/memory/load-repo-artifacts | ✓ |
| POST /runs/{run_id}/retrieval/index | ✓ |
| POST /runs/{run_id}/retrieval/query | ✓ |

Router imports are clean. No existing endpoints were broken.

---

## 2. Run/Memory Validation

**Status: PASS**

Context service:

- ✓ Verifies run exists (run_path.exists())
- ✓ Loads run_memory.json via load_run_memory
- ✓ Verifies iteration exists if iteration is provided (load_iteration_memory)
- ✓ Loads iteration_memory.json when requested
- ✓ Returns 404 for missing run
- ✓ Returns 400 for missing iteration (iteration_not_found)

---

## 3. Retrieval Integration

**Status: PASS**

- ✓ If query provided: retrieval query is executed; results injected into bundle
- ✓ If query not provided: retrieved_context is empty list
- ✓ Results trimmed to max_retrieval_results
- ✓ Retrieval entries include only: chunk_id, file, type, summary, source (no full chunk text)
- ✓ Retrieval failure (e.g. index missing) → 400 with clear message

---

## 4. Context Storage Verification

**Status: PASS**

- ✓ Bundles saved under backend/data/runs/<run_id>/context/
- ✓ Filenames: context_<AgentName>_001.json, 002, etc.
- ✓ Deterministic numbering per agent
- ✓ Valid JSON format
- ✓ API responses return project-relative paths

---

## 5. Context Bundle Structure

**Status: PASS**

Bundle includes:

- ✓ role
- ✓ global_constraints
- ✓ memory_summary
- ✓ iteration_context (optional, null when omitted)
- ✓ retrieved_context
- ✓ task
- ✓ output_format

Sections appear in deterministic order.

---

## 6. Global Constraints Verification

**Status: PASS**

global_constraints includes:

- ✓ Target repositories are Python FastAPI backends
- ✓ Testing framework is pytest
- ✓ Do not invent missing files or infrastructure
- ✓ Use only the provided repository context and retrieved evidence
- ✓ Be deterministic and evidence-based

---

## 7. Prompt Template Verification

**Status: PASS**

All 7 agents have templates:

- ✓ RepoAnalysisAgent
- ✓ TestStrategyAgent
- ✓ TestGenerationAgent
- ✓ FailureAnalysisAgent
- ✓ RefinementAgent
- ✓ RepairPlanAgent
- ✓ PromptGenerationAgent

Each includes: role text, default task fallback, output schema hint. Schema hints match design.

---

## 8. Memory Injection Quality

**Status: PASS**

memory_summary includes:

- ✓ repo_metadata
- ✓ counts: routes, schemas, services, models (iterations_completed)
- ✓ has_auth: boolean
- ✓ has_database: boolean
- ✓ has_repo_graph: boolean
- ✓ Compact inventories: route_inventory, schema_inventory, service_inventory, model_inventory
- ✓ Inventories truncated deterministically (sorted keys, max items)

---

## 9. Iteration Context Quality

**Status: PASS**

When iteration provided:

- ✓ iteration, status, strategy_summary, execution_results, failure_analysis, coverage_gaps, refinement_decision

When iteration not provided:

- ✓ iteration_context is null

---

## 10. Retrieved Context Quality

**Status: PASS**

retrieved_context entries include:

- ✓ chunk_id, file, type, summary, source
- ✓ No full code chunks
- ✓ Ordered by retrieval rank (from retrieval service)

---

## 11. Token Budget Enforcement

**Status: PASS**

- ✓ role, global_constraints, task, output_format always kept
- ✓ retrieved_context limited to max_retrieval_results (via compact_retrieval_results)
- ✓ memory_summary inventories trimmed (MAX_MEMORY_INVENTORY_ITEMS)
- ✓ iteration_context trimmed last (trim_iteration_context)
- ✓ Trimming order deterministic (sorted keys)

---

## 12. Module Boundary Check

**Status: PASS**

Logic is modular:

| Module | Responsibility |
|--------|----------------|
| prompt_templates.py | Agent templates |
| memory_injector.py | Memory summary |
| retrieval_injector.py | Compact retrieval format |
| task_builder.py | Task section |
| token_budget_manager.py | Size control |
| context_bundle_builder.py | Bundle orchestration |
| context_service.py | API orchestration |

Route handlers are thin; context_service orchestrates.

---

## 13. Failure Tolerance Check

**Status: PASS**

- ✓ Missing run → 404
- ✓ Missing iteration → 404
- ✓ Missing retrieval index (when query provided) → 400
- ✓ Retrieval failure → 400 (consistent: no build with empty retrieved_context)
- ✓ Unsupported agent → 400

---

## 14. Determinism Check

**Status: PASS** (fixes applied)

- ✓ Same run memory → same context bundle structure
- ✓ Same retrieval results → same bundle ordering
- ✓ Deterministic context file numbering (per agent)
- ✓ **Fix applied:** repo_metadata keys sorted; inventory item dict keys sorted; trim_memory_summary keys sorted

---

## 15. Future-Engine Leakage Check

**Status: PASS**

Engine #6 does **not** implement:

- Nova calls
- Bedrock calls
- Agent reasoning logic
- Test generation
- Failure analysis execution
- Repair planning execution

Agent names and schema hints are metadata only; no logic execution.

---

## 16. Manual Testability

**Status: PASS**

End-to-end flow works:

1. Import repo
2. Parse repo
3. Build graph
4. Initialize run
5. Load repo artifacts
6. Build retrieval index
7. Build context bundle

API responses match documentation.

---

## Fixes Applied

| Item | Change |
|------|--------|
| Determinism | Sorted repo_metadata keys in memory_injector |
| Determinism | Sorted inventory item dict keys in _compact_inventory |
| Determinism | Sorted gc.keys() in trim_memory_summary |

---

## Summary

Engine #6 (ContextBuilder Engine) is correctly implemented, deterministic, and stable. Three determinism fixes were applied. No future-engine leakage detected.
