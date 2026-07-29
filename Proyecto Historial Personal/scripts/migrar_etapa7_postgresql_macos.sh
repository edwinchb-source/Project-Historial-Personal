#!/usr/bin/env bash
set -Eeuo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "Este script corresponde a macOS."
  exit 1
fi

if [[ ! -x ".venv_server/bin/python" ]]; then
  echo "ERROR: no existe .venv_server."
  echo "Ejecute primero: bash scripts/instalar_servidor_local_macos.sh"
  exit 1
fi

ENV_FILE="$HOME/Library/Application Support/MAININ Workforce Planner/server/postgresql.env"
if [[ ! -f "$ENV_FILE" ]]; then
  echo "ERROR: PostgreSQL todavía no está configurado para MAININ."
  echo "Ejecute: bash scripts/instalar_postgresql_local_macos.sh"
  exit 1
fi

echo "============================================================"
echo "MAININ Workforce Planner - Migración Etapa 7"
echo "============================================================"
echo "Se crearán o actualizarán en PostgreSQL:"
echo "  - equipos técnicos"
echo "  - actividades técnicas"
echo "  - núcleo operativo y seguridad central (validación idempotente)"
echo "La base SQLite operativa solo será leída."
echo

bash scripts/detener_servidor_local_macos.sh >/dev/null 2>&1 || true
bash scripts/migrar_a_postgresql_local_macos.sh

echo
echo "MIGRACIÓN ETAPA 7 COMPLETADA"
echo "SQLite operativa: NO modificada"
echo "Siguiente paso: bash scripts/iniciar_servidor_local_macos.sh"
