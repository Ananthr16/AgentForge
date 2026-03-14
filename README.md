# AgentForge

AgentForge is an AI workspace that analyzes FastAPI repositories, generates pytest tests, runs them, analyzes failures, and produces repair plans.

## Purpose

AgentForge automates the workflow of:

1. **Repository Analysis** — Intake and parse FastAPI codebases
2. **Test Generation** — Generate pytest tests based on repository structure and API definitions
3. **Test Execution** — Run generated tests and capture results
4. **Failure Analysis** — Analyze test failures and identify root causes
5. **Repair Planning** — Produce actionable repair plans to fix failing tests

## High-Level Architecture

The system is organized into:

- **Backend** — FastAPI application providing APIs for repository intake, test execution, and orchestration
- **Frontend** — Next.js application for workspace presentation and user interaction
- **Engines** — Specialized components for repository parsing, knowledge graph construction, retrieval, context building, agent reasoning, and test execution

Architecture documents are available in:

- **[/architecture](/architecture)** — Core intelligence architecture, unified memory system, and build sequence specifications
- **[/engines](/engines)** — Individual engine specifications (Repository Intake, Parsing, Knowledge Graph, Unified Memory, Retrieval, ContextBuilder, Agent Reasoning, Test Execution, Orchestration, Workspace Presentation)

## Project Structure

```
AgentForge/
├── backend/          # FastAPI application
│   ├── app/
│   │   ├── api/      # API routes
│   │   ├── core/     # Core utilities (logging, etc.)
│   │   ├── engines/  # Engine implementations (to be added)
│   │   ├── services/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── utils/
│   │   └── main.py
│   ├── data/         # Repos, runs, and database
│   └── logs/
├── frontend/         # Next.js application
│   ├── app/
│   ├── components/
│   └── lib/
├── architecture/     # Architecture documentation
└── engines/          # Engine specification documents
```

## Getting Started

### Backend

```bash
# From project root - install dependencies
pip install -r backend/requirements.txt

# Run the server (from project root)
uvicorn backend.app.main:app --reload
```

The API will be available at `http://localhost:8000`. Data directories (`backend/data/`, `backend/data/repos/`, `backend/data/runs/`, `backend/logs/`) are created automatically on startup. Endpoints:

- `GET /` — Root
- `GET /health` — Health check

### Frontend

The frontend is a minimal Next.js skeleton. No UI is implemented yet.
