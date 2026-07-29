#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."

if [[ ! -x .venv_server/bin/python ]]; then
  echo "ERROR: No existe .venv_server. Ejecute primero:"
  echo "bash scripts/instalar_servidor_local_macos.sh"
  exit 1
fi

if [[ ! -f "$HOME/Library/Application Support/MAININ Workforce Planner/server/postgresql.env" ]]; then
  echo "ERROR: PostgreSQL MAININ todavía no está configurado."
  exit 1
fi

echo "Creando respaldo PostgreSQL previo a Etapa 8..."
bash scripts/crear_respaldo_postgresql_macos.sh

echo "Reiniciando API local con versión 3.0-alpha8..."
bash scripts/detener_servidor_local_macos.sh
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
            raise RuntimeError(
                f"La API respondió con estado {payload.get('status')!r}; se esperaba 'ok'."
            )

        if payload.get("api_version") != "3.0-alpha8":
            raise RuntimeError(
                f"La API respondió {payload.get('api_version')}; se esperaba 3.0-alpha8."
            )

        # Compatibilidad con ambos nombres usados por las etapas del servidor.
        database_engine = (
            payload.get("database_engine")
            or payload.get("database_backend")
        )
        if str(database_engine).lower() != "postgresql":
            raise RuntimeError(
                f"La API no está utilizando PostgreSQL. Motor informado: {database_engine!r}."
            )

        print("API Etapa 8 verificada: 3.0-alpha8 · PostgreSQL")
        break
    except Exception as exc:
        last_error = exc
        time.sleep(1)
else:
    raise SystemExit(f"ERROR: La API no quedó disponible: {last_error}")
PY

echo
echo "ACTUALIZACIÓN ETAPA 8 COMPLETADA"
echo "PostgreSQL: sin cambios de esquema"
echo "API local: 3.0-alpha8 activa"
echo "Respaldo previo: creado y verificado"
echo "Acceso desde internet: NO"
