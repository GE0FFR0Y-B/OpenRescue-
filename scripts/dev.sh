#!/usr/bin/env bash
# Lancement local sans Docker (SQLite) : API sur :8000, interface sur :5173
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m venv .venv && . .venv/bin/activate
pip install -q -r backend/requirements-dev.txt
( cd backend && python -m app.seed --demo && uvicorn app.main:app --reload --port 8000 ) &
( cd frontend && npm install --no-audit --no-fund && npm run dev ) &
wait
