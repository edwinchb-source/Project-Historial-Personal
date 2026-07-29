#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."

if [[ ! -x .venv_server/bin/python ]]; then
  echo "ERROR: No existe .venv_server. Ejecute primero:"
  echo "bash scripts/instalar_servidor_local_macos.sh"
  exit 1
fi

.venv_server/bin/python scripts/gestionar_servidor_local.py stop >/dev/null 2>&1 || true
.venv_server/bin/python scripts/gestionar_servidor_local.py prepare

echo
echo "BASE CENTRAL DE PRUEBA PREPARADA"
echo "La base operativa SQLite no fue modificada."
echo "Siguiente paso: bash scripts/iniciar_servidor_local_macos.sh"
