#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ML_DIR="$ROOT/acusticafauna-ML"
HOST="${ACUSTICAFAUNA_ML_HOST:-127.0.0.1}"
PORT="${ACUSTICAFAUNA_ML_PORT:-8010}"

echo "Root: $ROOT"
echo "ML dir: $ML_DIR"

if [ ! -d "$ML_DIR" ]; then
  echo "ERROR: No existe la carpeta ML: $ML_DIR" >&2
  exit 1
fi

cd "$ML_DIR"
echo "PWD: $(pwd)"

PY=".venv-ml/Scripts/python.exe"
[ -x "$PY" ] || PY=".venv-ml/bin/python"

if [ ! -x "$PY" ]; then
  echo "ERROR: No se encontro python en .venv-ml. Crea la venv e instala requirements-ml.txt." >&2
  exit 1
fi

"$PY" -c "import fastapi, uvicorn; import ml_api.main as m; print('ML app:', m.app.title)" >/dev/null

echo "URL ML: http://$HOST:$PORT"
echo "Docs ML: http://$HOST:$PORT/docs"
exec "$PY" -m uvicorn ml_api.main:app --host "$HOST" --port "$PORT" --reload

