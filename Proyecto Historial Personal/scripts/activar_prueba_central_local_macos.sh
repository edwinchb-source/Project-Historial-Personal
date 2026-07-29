#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."

if [[ ! -x .venv_server/bin/python ]]; then
  echo "ERROR: No existe .venv_server."
  exit 1
fi

.venv_server/bin/python scripts/gestionar_servidor_local.py status
.venv_server/bin/python scripts/gestionar_servidor_local.py test-mode

echo
echo "MODO PRUEBA CENTRAL CONFIGURADO"
echo "Cierre y vuelva a abrir la aplicación."
echo "Use el mismo usuario y contraseña de la base local."
