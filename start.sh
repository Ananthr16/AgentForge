#!/bin/bash
# Start AgentForge - Backend + Frontend
cd "$(dirname "$0")"

# Start backend
source .venv/Scripts/activate
uvicorn backend.app.main:app --reload --port 8000 --reload-dir backend/app &
BACKEND_PID=$!

# Start frontend
cd frontend
npm run dev &
FRONTEND_PID=$!

cd ..
echo ""
echo "=== AgentForge Running ==="
echo "Backend:  http://localhost:8000"
echo "Frontend: http://localhost:3000"
echo "API Docs: http://localhost:8000/docs"
echo "Press Ctrl+C to stop both"
echo ""

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM
wait
