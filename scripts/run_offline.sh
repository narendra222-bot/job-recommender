#!/usr/bin/env bash
# Run the full CareerAI on this laptop with NO internet (for demos / viva).
# Open http://localhost:8000 after "Application startup complete".
# Everything is local: jobs database, search models, OCR (Tesseract) and the
# "Why this job" AI text (Ollama, if it is running: `ollama serve`).
# Stop with Ctrl+C.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f frontend/dist/index.html ] || (cd frontend && pnpm build)
export HF_HUB_OFFLINE=1          # use the downloaded models, never the internet
exec uv run --offline uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
