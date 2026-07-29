#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."

if [[ ! -x .venv_server/bin/python ]]; then
  echo "ERROR: No existe .venv_server."
  echo "Ejecute: bash scripts/instalar_servidor_local_macos.sh"
  exit 1
fi

.venv_server/bin/python - <<'PY'
from services.remote_access_manager import RemoteAccessManager

status = RemoteAccessManager.start_quick_tunnel(wait_seconds=60)
print()
print("TÚNEL HTTPS TEMPORAL ACTIVO")
print(f"URL pública: {status.public_url}")
print(f"API local: {status.local_api_url}")
print("Aprobación de dispositivos: OBLIGATORIA")
print("PostgreSQL publicado directamente: NO")
print()
print("Esta URL cambia cuando el túnel se reinicia y no debe usarse como dirección productiva.")
PY
