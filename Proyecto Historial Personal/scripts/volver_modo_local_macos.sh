#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."

PYTHON_BIN="python3"
if [[ -x .venv_server/bin/python ]]; then
  PYTHON_BIN=".venv_server/bin/python"
fi
"$PYTHON_BIN" scripts/gestionar_servidor_local.py local-mode

echo
echo "MODO LOCAL RESTAURADO"
echo "Cierre y vuelva a abrir la aplicación."
