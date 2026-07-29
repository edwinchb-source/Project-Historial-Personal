#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ! -x .venv_server/bin/python ]]; then
  echo "No existe .venv_server. Ejecute primero: bash scripts/instalar_servidor_macos.sh"
  exit 1
fi
source .venv_server/bin/activate
exec python -m uvicorn server.app:app --host "${MAININ_SERVER_HOST:-127.0.0.1}" --port "${MAININ_SERVER_PORT:-8765}"
