# Engine #7 — Agent Reasoning Engine — Audit Report

**Date:** 2026-03-13  
**Scope:** Verify correctness, determinism, and stability of the Agent Reasoning Engine. No future engines. Stabilization only.

---

## 1. Route/API Verification

**Status: PASS**

All required agent routes exist and are correctly wired:

| Route | Method | Status |
|-------|--------|--------|
| POST /runs/{run_id}/agents/repo-analysis | POST | ✓ |
| POST /runs/{run_id}/agents/test-strategy | POST | ✓ |
| POST /runs/{run_id}/agents/test-generation | POST | ✓ |
| POST /runs/{run_id}/agents/failure-analysis | POST | ✓ |
| POST /runs/{run_id}/agents/refinement | POST | ✓ |
| POST /runs/{run_id}/agents/repair-plan | POST | ✓ |
| POST /runs/{run_id}/agents/prompt-generation | POST | ✓ |

Earlier routes remain functional:

| Route | Status |
|-------|--------|
| POST /runs/{run_id}/context/build | ✓ |
| POST /runs/{run_id}/retrieval/query | ✓ |
| POST /runs/{run_id}/memory/load-repo-artifacts | ✓ |

Router imports are clean. No earlier endpoints were broken.

---

## 2. Config/Env Verification

**Status: PASS**

`backend/app/config.py` supports:

- ✓ `BEDROCK_REGION` — loaded from env, default `us-east-1`
- ✓ `NOVA_TEXT_MODEL_ID` — loaded from env, default `us.amazon.nova-micro-v1:0`

Values are loaded from environment variables with sensible defaults. No credentials are hardcoded. AWS SDK uses default credential chain (env vars, ~/.aws/credentials, IAM role).

---

## 3. Bedrock Client Wrapper Verification

**Status: PASS**

- ✓ Uses boto3 Bedrock Runtime client
- ✓ Uses configured region from config
- ✓ Handles invocation errors cleanly (try/except, re-raises)
- ✓ Logs failures (nova_text.py logs "Nova invocation failed")
- ✓ Single reusable wrapper in `backend/app/utils/bedrock/client.py`
- ✓ No duplicate client construction logic

---

## 4. Prompt Assembly Quality

**Status: PASS**

`nova_text.py` assembles prompts using the ContextBundle structure:

- ✓ ROLE
- ✓ GLOBAL CONSTRAINTS
- ✓ MEMORY SUMMARY
- ✓ ITERATION CONTEXT
- ✓ RETRIEVED CONTEXT
- ✓ TASK
- ✓ OUTPUT FORMAT

The final prompt explicitly instructs the model to:

- ✓ Return valid JSON only
- ✓ Avoid markdown fences
- ✓ Follow the provided schema hint

---

## 5. Response Parser Quality

**Status: PASS**

`response_parser.py` handles:

- ✓ Raw JSON
- ✓ Fenced JSON blocks (```json ... ```)
- ✓ Leading/trailing text around JSON (strip, extract)
- ✓ Malformed but recoverable patterns (fallback extraction)

Parsing behavior is deterministic. On failure, clear errors are raised/logged ("Failed to parse model output").

---

## 6. Base Agent Contract

**Status: PASS**

`base_agent.py` handles:

- ✓ Loading/building context bundles
- ✓ Invoking Nova
- ✓ Parsing JSON output
- ✓ Saving artifacts
- ✓ Applying memory updates
- ✓ Logging failures

Per-agent classes only define agent-specific metadata (agent_name, default_stage, default_task, output_schema_hint, artifact_filename) and do not duplicate the full flow.

---

## 7. Agent Set Completeness

**Status: PASS**

All 7 agents exist and define required fields:

| Agent | agent_name | default_stage | default_task | output_schema_hint | artifact_filename |
|-------|------------|---------------|--------------|--------------------|-------------------|
| RepoAnalysisAgent | ✓ | ✓ | ✓ | ✓ | repo_analysis.json |
| TestStrategyAgent | ✓ | ✓ | ✓ | ✓ | test_strategy.json |
| TestGenerationAgent | ✓ | ✓ | ✓ | ✓ | generated_tests.json |
| FailureAnalysisAgent | ✓ | ✓ | ✓ | ✓ | failure_analysis.json |
| RefinementAgent | ✓ | ✓ | ✓ | ✓ | refinement_decision.json |
| RepairPlanAgent | ✓ | ✓ | ✓ | ✓ | repair_plan.json |
| PromptGenerationAgent | ✓ | ✓ | ✓ | ✓ | cursor_prompt.json |

---

## 8. Output Schema Alignment

**Status: PASS** (after fixes)

Each agent's schema hint matches its expected output shape:

| Agent | Expected Keys | Status |
|-------|---------------|--------|
| RepoAnalysisAgent | architecture_summary, modules, risk_areas, testing_targets | ✓ |
| TestStrategyAgent | test_strategy, coverage_map, priority_routes, fixtures_needed | ✓ |
| TestGenerationAgent | tests[{file_path, content}], assumptions | ✓ |
| FailureAnalysisAgent | failure_clusters, root_causes, environment_issues, code_issues | ✓ (fixed) |
| RefinementAgent | iteration_required, reason, recommended_focus, coverage_gaps | ✓ |
| RepairPlanAgent | issues, recommended_fixes, validation_steps | ✓ (fixed) |
| PromptGenerationAgent | cursor_prompt, summary | ✓ |

---

## 9. Context Bundle Consumption

**Status: PASS**

Each agent invocation:

- ✓ Ensures run exists
- ✓ Ensures context bundle is built or loaded correctly
- ✓ Respects iteration if provided
- ✓ Respects query if provided
- ✓ Respects max_retrieval_results
- ✓ Uses task_override when provided

Context build integration is correct.

---

## 10. Artifact Storage Verification

**Status: PASS**

Agent artifacts are saved under:

`backend/data/runs/<run_id>/artifacts/`

Expected files:

| Agent | Filename |
|-------|----------|
| RepoAnalysisAgent | repo_analysis.json |
| TestStrategyAgent | test_strategy.json |
| TestGenerationAgent | generated_tests.json |
| FailureAnalysisAgent | failure_analysis.json |
| RefinementAgent | refinement_decision.json |
| RepairPlanAgent | repair_plan.json |
| PromptGenerationAgent | cursor_prompt.json |

- ✓ Files are valid JSON
- ✓ Paths are project-relative in responses
- ✓ Artifact writes are deterministic (normalize_artifact enforces key order)

---

## 11. Memory Update Verification

**Status: PASS**

Memory updates are small and correct:

| Agent | Target | Status |
|-------|--------|--------|
| RepoAnalysisAgent | run_memory.global_context.repo_analysis_summary | ✓ |
| TestStrategyAgent | iteration_memory.strategy_summary | ✓ |
| FailureAnalysisAgent | iteration_memory.failure_analysis | ✓ |
| RefinementAgent | iteration_memory.refinement_decision, coverage_gaps | ✓ |
| PromptGenerationAgent | run_memory.final_outputs.cursor_prompt | ✓ |

- ✓ Updates happen only where intended
- ✓ Unrelated memory is not mutated
- ✓ Updates are deterministic

---

## 12. Request Body Handling

**Status: PASS**

Shared request schema `AgentInvokeRequest` supports:

- ✓ iteration (optional)
- ✓ query (optional)
- ✓ task_override (optional)
- ✓ max_retrieval_results (optional)

Endpoints handle omitted optional fields safely (Body(default=None), fallback to AgentInvokeRequest()).

---

## 13. Validation/Error Handling

**Status: PASS** (after fixes)

| Case | Expected | Status |
|------|----------|--------|
| Run not found | 404 | ✓ |
| Iteration missing when required | 404 | ✓ (fixed) |
| Retrieval index missing when query requires retrieval | 400 | ✓ |
| Unsupported agent config | 400/500 with clear message | ✓ |
| Model output invalid after parsing attempts | Clear 500 | ✓ |
| Artifact save failure | Clear 500 | ✓ |

Errors are logged.

---

## 14. Determinism Check

**Status: PASS** (after fixes)

Deterministic behavior verified in:

- ✓ Artifact filenames (fixed mapping)
- ✓ Saved JSON structure (normalize_artifact uses OUTPUT_SCHEMA_KEYS order)
- ✓ Memory updates
- ✓ Prompt assembly ordering
- ✓ Schema hint ordering
- ✓ Context consumption

---

## 15. Secret Handling Check

**Status: PASS**

- ✓ Code does not log raw AWS secrets
- ✓ Credentials are not hardcoded
- ✓ Config only references env variables / AWS SDK resolution
- ✓ Failures do not print secret material

---

## 16. Future-Engine Leakage Check

**Status: PASS**

Engine #7 did NOT implement:

- ✓ No automatic run orchestration
- ✓ No stage scheduling
- ✓ No iteration loops
- ✓ No pytest execution
- ✓ No frontend-specific logic

Manual agent invocation endpoints only. No automatic pipeline sequencing.

---

## 17. Manual Testability

**Status: PASS**

Sample agent endpoints can be tested end-to-end with:

1. Import repo
2. Parse repo
3. Build graph
4. Initialize run
5. Load repo artifacts
6. Build retrieval index
7. Call an agent endpoint (e.g. POST /runs/{run_id}/agents/repo-analysis)

See `engines/ENGINE_7_MANUAL_TESTING.md` for manual testing notes. If Bedrock cannot be tested live, code path and request formatting can be verified statically.

---

## Fixes Applied

| # | Issue | Fix |
|---|-------|-----|
| 1 | `iteration_required` and `iteration_not_found` returned 400; spec requires 404 | Updated `runs.py` to return 404 for these errors |
| 2 | FailureAnalysisAgent schema hint missing `environment_issues`, `code_issues` | Added to `OUTPUT_SCHEMA_HINTS` in `prompt_templates.py` |
| 3 | RepairPlanAgent schema hint missing `validation_steps` | Added to `OUTPUT_SCHEMA_HINTS` in `prompt_templates.py` |
| 4 | `normalize_artifact` produced non-deterministic key order | Rewrote to output keys in OUTPUT_SCHEMA_KEYS order; extra keys appended in sorted order |

---

**Audit complete.** Engine #7 is stable and aligned with the specification.
