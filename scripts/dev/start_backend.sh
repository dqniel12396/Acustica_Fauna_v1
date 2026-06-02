#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
BACKEND_ROOT="$ROOT/acusticafauna-General/acusticafauna-Back"
BACKEND_DIR="$BACKEND_ROOT/backend"
HOST="${ACUSTICAFAUNA_BACKEND_HOST:-127.0.0.1}"
PORT="${ACUSTICAFAUNA_BACKEND_PORT:-8000}"

export ACUSTICAFAUNA_ML_API_URL="${ACUSTICAFAUNA_ML_API_URL:-${ML_API_BASE_URL:-http://127.0.0.1:8010}}"
export ML_API_BASE_URL="${ML_API_BASE_URL:-$ACUSTICAFAUNA_ML_API_URL}"

echo "Root: $ROOT"
echo "Backend root: $BACKEND_ROOT"
echo "Backend dir: $BACKEND_DIR"
echo "ML API URL: $ACUSTICAFAUNA_ML_API_URL"

if [ ! -d "$BACKEND_DIR" ]; then
  echo "ERROR: No existe la carpeta backend: $BACKEND_DIR" >&2
  exit 1
fi

cd "$BACKEND_ROOT"
echo "PWD: $(pwd)"

PY="backend/.venv-backend/Scripts/python.exe"
[ -x "$PY" ] || PY="backend/.venv-backend/bin/python"

if [ ! -x "$PY" ]; then
  echo "ERROR: No se encontro python en backend/.venv-backend." >&2
  exit 1
fi

"$PY" -c "import fastapi, uvicorn, httpx; print('Backend deps OK')" >/dev/null

echo "URL backend: http://$HOST:$PORT"
echo "Docs backend: http://$HOST:$PORT/docs"
exec "$PY" -m uvicorn app.main:app --host "$HOST" --port "$PORT" --reload --app-dir backend

