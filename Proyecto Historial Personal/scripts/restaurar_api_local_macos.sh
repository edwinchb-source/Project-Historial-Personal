#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."

if [[ ! -x .venv_server/bin/python ]]; then
  echo "ERROR: No existe .venv_server."
  exit 1
fi

.venv_server/bin/python - <<'PY'
from services.ngrok_access_manager import NgrokAccessManager
try:
    NgrokAccessManager.stop_tunnel(restore_local_server=True)
except Exception:
    pass
url = NgrokAccessManager.configure_desktop_with_local_api()
print(f"Cliente configurado nuevamente en: {url}")
PY

echo "Cierre y vuelva a abrir MAININ Workforce Planner para aplicar el cambio."
