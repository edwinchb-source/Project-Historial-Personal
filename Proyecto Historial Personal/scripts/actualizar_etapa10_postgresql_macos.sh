#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."

if [[ ! -x .venv_server/bin/python ]]; then
  echo "ERROR: No existe .venv_server."
  echo "Ejecute: bash scripts/instalar_servidor_local_macos.sh"
  exit 1
fi

ENV_FILE="$HOME/Library/Application Support/MAININ Workforce Planner/server/postgresql.env"
if [[ ! -f "$ENV_FILE" ]]; then
  echo "ERROR: PostgreSQL MAININ no está configurado."
  exit 1
fi

echo "Creando respaldo PostgreSQL previo a Etapa 10..."
bash scripts/crear_respaldo_postgresql_macos.sh

echo "Reiniciando API local con versión 3.0-alpha10..."
bash scripts/detener_servidor_local_macos.sh >/dev/null 2>&1 || true
bash scripts/iniciar_servidor_local_macos.sh

.venv_server/bin/python - <<'PY'
import json
import time
import urllib.request

url = "http://127.0.0.1:8765/api/v1/health"
last_error = None
for _ in range(30):
    try:
        with urllib.request.urlopen(url, timeout=3) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if payload.get("status") != "ok":
            raise RuntimeError(f"Estado de API no válido: {payload.get('status')}")
        if payload.get("api_version") != "3.0-alpha10":
            raise RuntimeError(
                f"La API respondió {payload.get('api_version')}; se esperaba 3.0-alpha10."
            )
        engine = payload.get("database_engine") or payload.get("database_backend")
        if str(engine).lower() != "postgresql":
            raise RuntimeError(f"Motor central no válido: {engine!r}")
        print("API Etapa 10 verificada: 3.0-alpha10 · PostgreSQL")
        break
    except Exception as exc:
        last_error = exc
        time.sleep(1)
else:
    raise SystemExit(f"ERROR: La API no quedó disponible: {last_error}")
PY

echo
echo "ACTUALIZACIÓN ETAPA 10 COMPLETADA"
echo "PostgreSQL: sin cambios destructivos de esquema"
echo "Administración central: usuarios, roles, permisos, dispositivos y sesiones"
echo "API local: 3.0-alpha10 activa"
echo "Respaldo previo: creado y verificado"
echo "Modo de escritorio: LOCAL conservado"
echo "Acceso desde internet: NO"
