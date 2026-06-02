#!/usr/bin/env bash
set -euo pipefail

BACKEND_URL="${ACUSTICAFAUNA_BACKEND_URL:-http://127.0.0.1:8000}"
ML_URL="${ACUSTICAFAUNA_ML_API_URL:-${ML_API_BASE_URL:-http://127.0.0.1:8010}}"
FRONTEND_URL="${ACUSTICAFAUNA_FRONTEND_URL:-http://127.0.0.1:5173}"

failures=0

check_url() {
  local name="$1"
  local url="$2"
  echo "== $name"
  echo "GET $url"
  if curl -fsS --max-time 5 "$url" >/tmp/acusticafauna_check_response.txt; then
    echo "OK"
    head -c 500 /tmp/acusticafauna_check_response.txt
    echo
  else
    echo "ERROR: no respondio $url" >&2
    failures=$((failures + 1))
  fi
  echo
}

echo "Backend URL: $BACKEND_URL"
echo "ML URL: $ML_URL"
echo "Frontend URL: $FRONTEND_URL"
echo

check_url "Backend health" "$BACKEND_URL/api/health"
check_url "Backend full health" "$BACKEND_URL/api/health/full"
check_url "ML health" "$ML_URL/health"
check_url "Frontend" "$FRONTEND_URL"

if [ "$failures" -gt 0 ]; then
  echo "Servicios con error: $failures" >&2
  exit 1
fi

echo "Todos los servicios respondieron."

