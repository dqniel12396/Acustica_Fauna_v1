#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
FRONTEND_DIR="$ROOT/acusticafauna-General/acusticafauna-frontend"
HOST="${ACUSTICAFAUNA_FRONTEND_HOST:-127.0.0.1}"
PORT="${ACUSTICAFAUNA_FRONTEND_PORT:-5173}"

echo "Root: $ROOT"
echo "Frontend dir: $FRONTEND_DIR"

if [ ! -d "$FRONTEND_DIR" ]; then
  echo "ERROR: No existe la carpeta frontend: $FRONTEND_DIR" >&2
  exit 1
fi

if ! command -v npm >/dev/null 2>&1; then
  echo "ERROR: npm no esta en PATH." >&2
  exit 1
fi

cd "$FRONTEND_DIR"
echo "PWD: $(pwd)"

if [ ! -d "node_modules" ]; then
  echo "ERROR: falta node_modules. Ejecuta npm install en $FRONTEND_DIR." >&2
  exit 1
fi

echo "URL frontend: http://$HOST:$PORT"
exec npm run dev -- --host "$HOST" --port "$PORT"

