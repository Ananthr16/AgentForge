# Engine #7 — Agent Reasoning Engine — Manual Testing Notes

## 1. Files Created/Updated

### Created
- `backend/app/utils/bedrock/client.py` — Bedrock Runtime client wrapper
- `backend/app/utils/bedrock/nova_text.py` — Nova text invocation, prompt assembly
- `backend/app/utils/bedrock/response_parser.py` — JSON parsing with recovery
- `backend/app/utils/agent_engine/base_agent.py` — Base agent abstraction
- `backend/app/utils/agent_engine/common.py` — Artifact filenames, schema keys
- `backend/app/utils/agent_engine/repo_analysis_agent.py`
- `backend/app/utils/agent_engine/test_strategy_agent.py`
- `backend/app/utils/agent_engine/test_generation_agent.py`
- `backend/app/utils/agent_engine/failure_analysis_agent.py`
- `backend/app/utils/agent_engine/refinement_agent.py`
- `backend/app/utils/agent_engine/repair_plan_agent.py`
- `backend/app/utils/agent_engine/prompt_generation_agent.py`
- `backend/app/services/agent_service.py` — Agent invocation orchestration

### Updated
- `backend/app/config.py` — BEDROCK_REGION, NOVA_TEXT_MODEL_ID
- `backend/app/schemas/runs.py` — AgentInvokeRequest, AgentInvokeResponse
- `backend/app/api/routes/runs.py` — 7 agent endpoints
- `backend/app/utils/context_builder/prompt_templates.py` — Output schema hints aligned with agent outputs

---

## 2. Required Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| BEDROCK_REGION | us-east-1 | AWS region for Bedrock |
| NOVA_TEXT_MODEL_ID | us.amazon.nova-lite-v1:0 | Nova model ID |

**AWS credentials** must be configured (e.g. `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, or `~/.aws/credentials`).

---

## 3. How to Run Backend

```bash
cd NOVA_V2
export AWS_PROFILE=your-profile  # if using named profile
uvicorn backend.app.main:app --host 127.0.0.1 --port 8026
```

---

## 4. Prerequisites

Before invoking agents:

1. Import repo
2. Parse repo
3. Build graph
4. Initialize run
5. Load repo artifacts
6. Build retrieval index (required if using `query` in agent request)

---

## 5. Sample Agent Endpoint Calls

### RepoAnalysisAgent (no iteration, no query)

```bash
curl -X POST http://127.0.0.1:8026/runs/{run_id}/agents/repo-analysis \
  -H "Content-Type: application/json" \
  -d '{}'
```

### TestGenerationAgent (with query for retrieval)

```bash
curl -X POST http://127.0.0.1:8026/runs/{run_id}/agents/test-generation \
  -H "Content-Type: application/json" \
  -d '{
    "query": "route context for GET /",
    "task_override": "Generate pytest tests for the root route",
    "max_retrieval_results": 8
  }'
```

### TestStrategyAgent (requires iteration)

```bash
curl -X POST http://127.0.0.1:8026/runs/{run_id}/agents/test-strategy \
  -H "Content-Type: application/json" \
  -d '{"iteration": 1}'
```

---

## 6. Where Artifacts Are Stored

| Agent | Artifact File |
|-------|---------------|
| RepoAnalysisAgent | repo_analysis.json |
| TestStrategyAgent | test_strategy.json |
| TestGenerationAgent | generated_tests.json |
| FailureAnalysisAgent | failure_analysis.json |
| RefinementAgent | refinement_decision.json |
| RepairPlanAgent | repair_plan.json |
| PromptGenerationAgent | cursor_prompt.json |

All under: `backend/data/runs/<run_id>/artifacts/`

---

## 7. Bedrock Request Format

The Nova wrapper uses the `messages-v1` schema:

- **system**: Instructions to return valid JSON only
- **messages**: Single user message containing the assembled prompt
- **inferenceConfig**: maxTokens=4096, temperature=0.3, topP=0.9

The prompt is assembled from the context bundle in this order:

1. ROLE  
2. GLOBAL CONSTRAINTS  
3. MEMORY SUMMARY  
4. ITERATION CONTEXT (if present)  
5. RETRIEVED CONTEXT (if present)  
6. TASK  
7. OUTPUT FORMAT (schema hint)

---

## 8. Assumptions

- Nova model supports the `messages-v1` request schema
- Response body structure: `output.message.content[].text` or similar
- Extended timeouts (60 min) configured for Bedrock client
- Agents that require iteration: TestStrategyAgent, FailureAnalysisAgent, RefinementAgent
