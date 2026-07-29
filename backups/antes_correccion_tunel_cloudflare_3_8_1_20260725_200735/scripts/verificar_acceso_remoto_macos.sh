#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."

if [[ ! -x .venv_server/bin/python ]]; then
  echo "ERROR: No existe .venv_server."
  exit 1
fi

.venv_server/bin/python - <<'PY'
import json
from services.remote_access_manager import RemoteAccessManager

status = RemoteAccessManager.status()
print(json.dumps(status.as_dict(), ensure_ascii=False, indent=2))
if not status.installed:
    raise SystemExit("ERROR: cloudflared no está instalado.")
if not status.running:
    raise SystemExit("ERROR: El túnel no está ejecutándose.")
if not status.public_url:
    raise SystemExit("ERROR: El túnel no tiene URL pública.")
if str((status.health or {}).get("status") or "").lower() != "ok":
    raise SystemExit("ERROR: La URL pública no responde correctamente.")
if str((status.health or {}).get("database_engine") or "").lower() != "postgresql":
    raise SystemExit("ERROR: La API pública no está usando PostgreSQL.")
if not bool((status.health or {}).get("approved_devices_required")):
    raise SystemExit("ERROR: La autorización de dispositivos no está activada.")
print()
print("ACCESO REMOTO TEMPORAL: OK")
print(status.public_url)
PY
