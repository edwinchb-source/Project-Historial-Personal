#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."

if [[ ! -x .venv_server/bin/python ]]; then
  echo "ERROR: No existe .venv_server. Ejecute primero:"
  echo "bash scripts/instalar_servidor_local_macos.sh"
  exit 1
fi

.venv_server/bin/python scripts/gestionar_servidor_local.py start
BACKEND="$(.venv_server/bin/python - <<'PY'
from services.local_server_manager import LocalServerManager
print(LocalServerManager.database_backend().upper())
PY
)"

echo
echo "SERVIDOR LOCAL ACTIVO EN http://127.0.0.1:8765"
echo "Motor central: $BACKEND"
echo "No está publicado en internet."
