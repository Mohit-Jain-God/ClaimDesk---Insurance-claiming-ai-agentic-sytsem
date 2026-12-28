#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
test -x .venv/bin/python || { echo "Complete the Python setup in README.md first." >&2; exit 1; }
test -f frontend/dist/index.html || npm --prefix frontend run build
entry=claimdesk.server:create_app
if [ "${CLAIMDESK_DEMO:-0}" = 1 ]; then entry=claimdesk.api:app; export CLAIMDESK_LIVE=0; fi
export CLAIMDESK_DEMO="${CLAIMDESK_DEMO:-0}"
exec .venv/bin/python -m uvicorn "$entry" --host 127.0.0.1 --port "${PORT:-8000}" --no-access-log
