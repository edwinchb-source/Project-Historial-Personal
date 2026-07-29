#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."

if [[ ! -x .venv_server/bin/python ]]; then
  echo "El entorno .venv_server no está instalado."
  exit 0
fi

.venv_server/bin/python scripts/gestionar_servidor_local.py stop

echo
echo "SERVIDOR LOCAL DETENIDO"
