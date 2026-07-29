#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."

if [[ ! -x .venv_server/bin/python ]]; then
  echo "ERROR: No existe .venv_server."
  echo "Ejecute: bash scripts/instalar_servidor_local_macos.sh"
  exit 1
fi

if ! command -v ngrok >/dev/null 2>&1; then
  echo "ERROR: ngrok no está instalado."
  echo "Ejecute: bash scripts/instalar_ngrok_macos.sh"
  exit 1
fi

if ! ngrok config check >/dev/null 2>&1; then
  echo "ERROR: la configuración ngrok no es válida."
  exit 1
fi

bash scripts/detener_tunel_prueba_macos.sh >/dev/null 2>&1 || true
bash scripts/detener_servidor_local_macos.sh >/dev/null 2>&1 || true
bash scripts/iniciar_servidor_local_macos.sh

.venv_server/bin/python -m unittest -v tests.test_acceso_remoto_ngrok_3_8_2

echo
echo "CONEXIÓN REMOTA COMPATIBLE CON DESKTOP 4.0"
echo "Proveedor remoto de prueba: ngrok"
echo "PostgreSQL: NO modificado"
echo "SQLite: NO modificada"
echo "API local: disponible en http://127.0.0.1:8765"
echo "Siguiente paso: bash scripts/iniciar_tunel_prueba_macos.sh"
