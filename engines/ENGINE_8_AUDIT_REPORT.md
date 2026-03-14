# Engine #8 — Test Execution Engine — Audit Report

**Date:** 2026-03-13  
**Scope:** Verify correctness, determinism, and stability of the Test Execution Engine. No future engines. Stabilization only.

---

## 1. Route/API Verification

**Status: PASS**

All required execution routes exist and are correctly wired:

| Route | Method | Status |
|-------|--------|--------|
| POST /runs/{run_id}/execution/prepare | POST | ✓ |
| POST /runs/{run_id}/execution/run | POST | ✓ |
| GET /runs/{run_id}/execution/latest | GET | ✓ |
| GET /runs/{run_id}/iterations/{iteration}/execution | GET | ✓ |

Earlier routes remain functional:

| Route | Status |
|-------|--------|
| POST /runs/{run_id}/agents/repo-analysis | ✓ |
| POST /runs/{run_id}/agents/test-generation | ✓ |
| POST /runs/{run_id}/memory/load-repo-artifacts | ✓ |

Router imports are clean. No earlier endpoints were broken.

---

## 2. Run/Iteration Validation

**Status: PASS**

Execution service:

- ✓ Verifies run exists (run_path.exists())
- ✓ Verifies iteration exists (iter_path.exists())
- ✓ Verifies repo exists (repo_id from run memory, source_root resolved)
- ✓ Resolves repo_id correctly from run_memory
- ✓ Resolves repo source path from repo_metadata.source_path or default layout

Error mapping:

- ✓ Missing run → 404 (run_not_found)
- ✓ Missing iteration → 404 (iteration_not_found)
- ✓ Missing repo source → 404 (repo_source_missing)
- ✓ Missing repo_id → 404 (repo_missing) — fixed during audit

---

## 3. Generated Test Artifact Validation

**Status: PASS** (after fixes)

Engine loads generated tests from:

- ✓ `backend/data/runs/<run_id>/artifacts/generated_tests.json`
- ✓ Iteration-local `iterations/iteration_<n>/generated_tests.json` if present

Behavior:

- ✓ File must exist before prepare/run
- ✓ Malformed JSON → 400 (malformed_generated_tests) — fixed: now distinguished from missing
- ✓ Missing "tests" field or invalid type → 400 (malformed_generated_tests)

Test objects:

- ✓ Require `file_path` and `content`
- ✓ Malformed items (non-dict, missing fields) are skipped
- ✓ Path traversal in file_path is rejected

---

## 4. Workspace Creation Verification

**Status: PASS**

Workspace location:

- ✓ `backend/data/runs/<run_id>/execution/workspace/`

Behavior:

- ✓ Workspace is recreated deterministically on prepare (shutil.rmtree then mkdir)
- ✓ Old workspace contents are cleared safely
- ✓ Workspace path is project-relative in responses (to_project_relative)
- ✓ Deletion is scoped to workspace path only; run_id validated to prevent traversal

---

## 5. Repository Copy Safety

**Status: PASS**

Repository source is copied from:

- ✓ `backend/data/repos/<repo_id>/source/` (or repo_metadata.source_path if set)

Confirmations:

- ✓ Original repo source is never modified (copy only)
- ✓ Copy preserves directory structure (iterdir + copytree/copy2)
- ✓ Hidden files and binaries are copied; no special handling that would break copy
- ✓ Copy uses shutil; deterministic
- ✓ run_id sanitization prevents path traversal in workspace path

---

## 6. Test Writing Logic

**Status: PASS** (after fixes)

- ✓ Parent directories created automatically (target.parent.mkdir(parents=True))
- ✓ File paths normalized (lstrip("/"), replace "\\" with "/")
- ✓ Path traversal rejected (".." in path, resolve + relative_to check)
- ✓ Test files written exactly as provided (write_text)
- ✓ Writing does not overwrite unrelated source (tests written into workspace after repo copy)
- ✓ Deterministic: tests written in list order

---

## 7. Dependency Installation Verification

**Status: PASS**

- ✓ Detects requirements.txt in workspace root
- ✓ Attempts `pip install -r requirements.txt`
- ✓ Captures stdout/stderr
- ✓ Respects timeout (120 seconds default)
- ✓ Failure does NOT abort execution; recorded in dependency_install metadata
- ✓ If requirements.txt does not exist, installation skipped
- ✓ Uses subprocess with list args (no shell injection)

---

## 8. Pytest Execution Verification

**Status: PASS**

- ✓ Command: `pytest -q --maxfail=50 --disable-warnings .`
- ✓ stdout captured
- ✓ stderr captured
- ✓ exit code captured
- ✓ Timeout handling (300 seconds default)
- ✓ Pytest runs with cwd=workspace
- ✓ subprocess.run with list args (no shell=True, no injection)

---

## 9. Result Parsing Verification

**Status: PASS**

Parsed output includes:

- ✓ tests_passed
- ✓ tests_failed
- ✓ tests_errors
- ✓ tests_skipped
- ✓ summary_line

- ✓ Parsing robust to pytest output variations (regex-based)
- ✓ Test failures (exit_code 1) do NOT produce HTTP 500
- ✓ Collection errors (exit_code 2) still produce execution_results.json
- ✓ Only timeout and pytest-not-found return 500

---

## 10. Execution Artifact Storage Verification

**Status: PASS**

Global execution artifacts:

- ✓ `backend/data/runs/<run_id>/execution/latest_execution.json`
- ✓ `backend/data/runs/<run_id>/execution/latest_pytest_output.log`

Iteration artifacts:

- ✓ `backend/data/runs/<run_id>/iterations/iteration_<n>/execution_results.json`
- ✓ `backend/data/runs/<run_id>/iterations/iteration_<n>/pytest_output.log`

- ✓ JSON structure valid and deterministic (fixed key order in result_parser)
- ✓ API responses return project-relative paths

---

## 11. Iteration Memory Update Verification

**Status: PASS**

- ✓ `iteration_memory.execution_results = execution_results_json`
- ✓ Only this field updated
- ✓ Unrelated iteration memory fields unchanged
- ✓ Update occurs after execution completes
- ✓ Uses load_iteration_memory / save_iteration_memory

---

## 12. Service Layer Structure

**Status: PASS**

- ✓ execution_service.py orchestrates execution
- ✓ workspace_manager.py handles workspace creation
- ✓ test_writer.py writes tests
- ✓ dependency_installer.py installs dependencies
- ✓ pytest_runner.py runs pytest
- ✓ result_parser.py parses output
- ✓ Route handlers remain thin (delegate to service, map errors)

---

## 13. Error Handling Verification

**Status: PASS**

| Case | HTTP | Status |
|------|------|--------|
| Run not found | 404 | ✓ |
| Iteration not found | 404 | ✓ |
| Repo source missing | 404 | ✓ |
| Repo missing (no repo_id) | 404 | ✓ (fixed) |
| Generated tests missing | 404 | ✓ |
| Malformed generated_tests.json | 400 | ✓ |
| Workspace creation failure | 500 | ✓ |
| Artifact save failure | 500 | ✓ |
| Pytest timeout / not found | 500 | ✓ |
| Pytest test failures | 200 + execution_results | ✓ (not 500) |

---

## 14. Determinism Check

**Status: PASS**

- ✓ Workspace rebuild: deterministic (clear + create)
- ✓ Artifact filenames: fixed
- ✓ JSON output: result_parser uses fixed key order
- ✓ Execution summary structure: consistent
- ✓ Repeated runs produce stable artifact formats

---

## 15. Security/Safety Check

**Status: PASS** (after fixes)

- ✓ subprocess commands use list args, no shell=True
- ✓ Workspace isolation: run_id validated (no "..", "/", "\\")
- ✓ file_path from generated_tests cannot escape workspace (relative_to check)
- ✓ Repo copy uses source_root from validated config; no user-controlled path
- ✓ Path traversal in test_writer: reject "..", resolve + relative_to

---

## 16. Future-Engine Leakage Check

**Status: PASS**

Engine #8 did NOT implement:

- ✓ No automatic iteration loops
- ✓ No failure analysis logic
- ✓ No repair planning
- ✓ No orchestration scheduling
- ✓ No frontend presentation logic

Manual execution endpoints only.

---

## 17. Manual Testability

**Status: PASS**

Full flow documented in `engines/ENGINE_8_MANUAL_TESTING.md`:

1. Import repo
2. Parse repo
3. Build graph
4. Initialize run
5. Load repo artifacts
6. Build retrieval index
7. Generate tests
8. Prepare execution workspace
9. Run pytest
10. Inspect execution results (GET latest, GET iteration)

---

## Fixes Applied

| # | Issue | Fix |
|---|-------|-----|
| 1 | `repo_missing` returned 500; spec requires 404 | Added `repo_missing` to 404 mapping in prepare and run routes |
| 2 | Malformed JSON indistinguishable from missing file | Updated `_load_generated_tests` to check file existence first; return `malformed_generated_tests` when file exists but JSON invalid |
| 3 | Path traversal risk in test_writer | Added `target.resolve().relative_to(workspace.resolve())` check; skip paths that escape workspace |
| 4 | run_id path traversal risk | Added `_validate_run_id` to reject run_id containing "..", "/", "\\"; applied in prepare, run, get_latest, get_iteration |
| 5 | GET /execution/latest returned execution_result_path: null | Populate execution_result_path from execution.iteration when available |

---

**Audit complete.** Engine #8 is stable and aligned with the specification.
