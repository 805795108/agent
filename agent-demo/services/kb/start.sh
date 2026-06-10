#!/usr/bin/env bash
set -euo pipefail

SERVICE_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="${KB_PYTHON:-$SERVICE_ROOT/.venv/bin/python}"

if [ ! -x "$PYTHON_BIN" ]; then
  echo "defect-kb venv not found at $PYTHON_BIN" >&2
  echo "Run: make kb-setup" >&2
  exit 1
fi

export DEFECT_KB_ENGINE="${DEFECT_KB_ENGINE:-$SERVICE_ROOT/engine}"
export DEFECT_KB_ROOT="${DEFECT_KB_ROOT:-$SERVICE_ROOT}"
export KB_HOST="${KB_HOST:-127.0.0.1}"
export KB_PORT="${KB_PORT:-8765}"

cd "$SERVICE_ROOT"
exec "$PYTHON_BIN" -m server.kb_service
