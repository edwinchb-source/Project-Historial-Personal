#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."

if [[ ! -x .venv_server/bin/python ]]; then
  echo "ERROR: No existe .venv_server."
  exit 1
fi

.venv_server/bin/python - <<'PY'
import json
import time
from services.ngrok_access_manager import NgrokAccessManager

deadline = time.time() + 90
last = None
while time.time() < deadline:
    status = NgrokAccessManager.status()
    last = status
    health = status.health or {}
    if (
        status.installed
        and status.authenticated
        and status.running
        and status.public_url
        and str(health.get("status") or "").lower() == "ok"
        and str(health.get("database_engine") or "").lower() == "postgresql"
        and str(health.get("remote_provider") or "").lower() == "ngrok"
        and bool(health.get("approved_devices_required"))
    ):
        print(json.dumps(status.as_dict(), ensure_ascii=False, indent=2))
        print()
        print("ACCESO REMOTO NGROK: OK")
        print(status.public_url)
        raise SystemExit(0)
    time.sleep(2)

status = last or NgrokAccessManager.status()
print(json.dumps(status.as_dict(), ensure_ascii=False, indent=2))
if not status.installed:
    raise SystemExit("ERROR: ngrok no está instalado.")
if not status.authenticated:
    raise SystemExit("ERROR: ngrok no tiene un authtoken válido.")
if not status.running:
    raise SystemExit("ERROR: El túnel ngrok no está ejecutándose.")
if not status.public_url:
    raise SystemExit("ERROR: ngrok no entregó una URL pública.")
raise SystemExit(
    "ERROR: La URL pública no respondió dentro de 90 segundos. "
    f"Detalle: {status.error or 'sin respuesta'}"
)
PY
