#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."

if [[ ! -x .venv_server/bin/python ]]; then
  echo "ERROR: No existe .venv_server. Ejecute primero:"
  echo "bash scripts/instalar_servidor_local_macos.sh"
  exit 1
fi

.venv_server/bin/python - <<'PY'
import json
from services.postgresql_local_manager import PostgreSQLLocalManager
status = PostgreSQLLocalManager.status()
print(json.dumps(status.as_dict(), ensure_ascii=False, indent=2))
if not status.installed:
    raise SystemExit("PostgreSQL 16 no está instalado.")
if not status.configured:
    raise SystemExit("PostgreSQL no está configurado para MAININ.")
if not status.connection_ok:
    raise SystemExit(f"PostgreSQL no acepta la conexión: {status.error}")
print("\nPOSTGRESQL LOCAL: OK")
PY
