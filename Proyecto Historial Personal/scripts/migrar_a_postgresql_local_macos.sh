#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "ERROR: Este script corresponde a macOS."
  exit 1
fi
if [[ ! -x .venv_server/bin/python ]]; then
  echo "ERROR: No existe .venv_server. Ejecute primero:"
  echo "bash scripts/instalar_servidor_local_macos.sh"
  exit 1
fi

DATA_DIR="$HOME/Library/Application Support/MAININ Workforce Planner/server"
ENV_FILE="$DATA_DIR/postgresql.env"
if [[ ! -f "$ENV_FILE" ]]; then
  echo "ERROR: PostgreSQL no está configurado. Ejecute primero:"
  echo "bash scripts/instalar_postgresql_local_macos.sh"
  exit 1
fi

set -a
# shellcheck disable=SC1090
source "$ENV_FILE"
set +a
export MAININ_SERVER_DATA_DIR="$DATA_DIR"
export MAININ_LEGACY_SQLITE_PATH="$(.venv_server/bin/python - <<'PY'
from services.runtime_paths import database_path
print(database_path())
PY
)"

bash scripts/detener_servidor_local_macos.sh >/dev/null 2>&1 || true
bash scripts/verificar_postgresql_local_macos.sh >/dev/null

PREFIX="$(brew --prefix postgresql@16)"
export PATH="$PREFIX/bin:$PATH"
STAMP="$(date +%Y%m%d_%H%M%S)"
BACKUP="$DATA_DIR/backups/postgresql_antes_migracion_$STAMP.dump"
mkdir -p "$DATA_DIR/backups"

PGPASSWORD="$MAININ_PG_PASSWORD" pg_dump \
  -h "$MAININ_PG_HOST" -p "$MAININ_PG_PORT" \
  -U "$MAININ_PG_USER" -d "$MAININ_PG_DATABASE" \
  -Fc -f "$BACKUP"

echo "Validando migración sin escritura..."
.venv_server/bin/python scripts/migrar_sqlite_a_central.py \
  --source "$MAININ_LEGACY_SQLITE_PATH" --dry-run \
  > "$DATA_DIR/migracion_postgresql_previa_$STAMP.json"

echo "Migrando datos válidos a PostgreSQL..."
.venv_server/bin/python scripts/migrar_sqlite_a_central.py \
  --source "$MAININ_LEGACY_SQLITE_PATH" \
  > "$DATA_DIR/migracion_postgresql_$STAMP.json"

.venv_server/bin/python - <<'PY'
from server.database import CentralDatabase
from server.settings import ServerSettings
from services.postgresql_local_manager import PostgreSQLLocalManager
status = PostgreSQLLocalManager.status()
assert status.connection_ok, status.error
settings = ServerSettings.load()
db = CentralDatabase(settings)
assert db.engine.dialect.name == "postgresql", db.engine.dialect.name
assert db.ping()
print("Verificación PostgreSQL y SQLAlchemy: OK")
PY

echo
echo "MIGRACIÓN A POSTGRESQL COMPLETADA"
echo "Base SQLite operativa: NO modificada"
echo "Respaldo PostgreSQL previo: $BACKUP"
echo "Reporte: $DATA_DIR/migracion_postgresql_$STAMP.json"
echo "Modo del escritorio: LOCAL conservado"
echo
echo "Siguiente paso:"
echo "bash scripts/iniciar_servidor_local_macos.sh"
