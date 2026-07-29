#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."

if [[ ! -x .venv_server/bin/python ]]; then
  echo "ERROR: No existe .venv_server."
  exit 1
fi

.venv_server/bin/python - <<'PY'
from services.ngrok_access_manager import NgrokAccessManager
NgrokAccessManager.stop_tunnel(restore_local_server=True)
print("TÚNEL NGROK DE PRUEBA DETENIDO")
print("La API quedó nuevamente protegida para uso local.")
PY
