#!/usr/bin/env bash
# Serve CareerAI for a public link from this laptop:
#   1) builds the web app, 2) runs ONE server on :8080 with the public database
#   (jobs + demo account only) and a team password, 3) you open a tunnel:
#        cloudflared tunnel --url http://localhost:8080
# Stop with Ctrl+C. Make the public database first: uv run python scripts/make_public_db.py
set -euo pipefail
cd "$(dirname "$0")/.."

[ -f data/public.db ] || uv run python scripts/make_public_db.py
if [ ! -s data/.team_password ]; then
  python3 -c "import secrets; print(secrets.token_urlsafe(9))" > data/.team_password
  chmod 600 data/.team_password
fi
(cd frontend && pnpm build >/dev/null)

echo "Team password (Grader mode): $(cat data/.team_password)"
echo "Now, in another terminal:  cloudflared tunnel --url http://localhost:8080"
JR_DATABASE_URL="sqlite:///$PWD/data/public.db" \
JR_UPLOAD_DIR="$PWD/data/public_uploads" \
JR_TEAM_PASSWORD="$(cat data/.team_password)" \
  exec uv run uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8080
