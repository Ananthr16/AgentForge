# AgentForge Testing Readiness Report

**Date:** March 13, 2026

---

## 1. Project Structure Verification

| Folder | Status |
|--------|--------|
| `backend/` | ✅ Exists |
| `frontend/` | ✅ Exists |
| `architecture/` | ✅ Exists |
| `engines/` | ✅ Exists |
| `example_repos/` | ✅ Exists (`example_repos/repo_1/fastapi_demo_repo/`) |

---

## 2. Backend Setup

```bash
pip install -r backend/requirements.txt
```

**Status:** Dependencies installed (from project `.venv`).

**Requirements:** `backend/requirements.txt` includes:
- fastapi, uvicorn, pydantic, sqlalchemy>=2.0.0, boto3, etc.

---

## 3. Environment Variables

**File:** `.env` (project root)

| Variable | Status |
|----------|--------|
| BEDROCK_REGION | ✅ Present |
| NOVA_TEXT_MODEL_ID | ✅ Present |
| AWS_ACCESS_KEY_ID | ✅ Present |
| AWS_SECRET_ACCESS_KEY | ✅ Present |

---

## 4. Backend Server

**Command:**
```bash
uvicorn backend.app.main:app --reload
```

**⚠️ IMPORTANT:** The backend must be run with the project's virtual environment activated. The system Python (Anaconda) has an older SQLAlchemy that lacks `mapped_column`, causing:

```
ImportError: cannot import name 'mapped_column' from 'sqlalchemy.orm'
```

**Correct startup sequence:**
```bash
cd /Users/ananthramkumar/Documents/NOVA_V2
source .venv/bin/activate
uvicorn backend.app.main:app --reload
```

**Endpoints to verify:**
- `GET http://localhost:8000/` → `{"message":"AgentForge API","status":"ok"}`
- `GET http://localhost:8000/health` → `{"status":"healthy"}`

**Current status:** Backend is not responding correctly. Ensure port 8000 is free, then start with the venv activated.

---

## 5. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

**Status:** Dependencies installed. Frontend runs at `http://localhost:3000`.

---

## 6. Frontend Environment Variable

**File:** `frontend/.env.local`

| Variable | Status |
|----------|--------|
| NEXT_PUBLIC_ORCHESTRATOR_URL=http://localhost:8000 | ✅ Present |

---

## 7. Testing Readiness Checklist

| Item | Status |
|------|--------|
| Backend running on port 8000 | ⚠️ Start with venv: `source .venv/bin/activate` then `uvicorn backend.app.main:app --reload` |
| Frontend running on port 3000 | ✅ |
| Import repository page loads | ✅ |
| Repo page loads | ✅ |
| Run page loads | ✅ |

---

## 8. Exact Next Steps for Testing

### 1. Start backend (if not running)
```bash
cd /Users/ananthramkumar/Documents/NOVA_V2
source .venv/bin/activate
uvicorn backend.app.main:app --reload
```

### 2. Start frontend (if not running)
```bash
cd /Users/ananthramkumar/Documents/NOVA_V2/frontend
npm run dev
```

### 3. ZIP for import
A sample ZIP already exists: `example_repos/repo_1/fastapi_demo_repo.zip`

Or create one manually:
```bash
cd /Users/ananthramkumar/Documents/NOVA_V2
zip -r fastapi_demo.zip example_repos/repo_1/fastapi_demo_repo -x "*.pyc" -x "__pycache__/*"
```

### 4. Test flow in the UI

1. **Import repo**
   - Open http://localhost:3000
   - Click "Choose ZIP file"
   - Select `example_repos/repo_1/fastapi_demo_repo.zip` (or your own zip)
   - Wait for import to complete → redirects to repo page

2. **Parse repo**
   - On the repo page, click "Parse Repository"
   - Wait for parsing to complete
   - Artifacts list should appear

3. **Build graph**
   - Click "Build Graph"
   - Wait for graph build to complete

4. **Create run**
   - Click "Create Run"
   - Wait for run creation → redirects to run page

5. **Start orchestration**
   - On the run page, click "Run AgentForge Pipeline"
   - Monitor pipeline stages in the right panel
   - Inspect artifacts in the center tabs

---

## Summary

- **Project structure:** OK
- **Environment variables:** OK
- **.env:** Present with required vars
- **Backend:** Run with `source .venv/bin/activate` before uvicorn to avoid SQLAlchemy import error
- **Frontend:** OK
