#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."

DATA_DIR="$HOME/Library/Application Support/MAININ Workforce Planner/server"
ENV_FILE="$DATA_DIR/postgresql.env"
if [[ ! -f "$ENV_FILE" ]]; then
  echo "ERROR: No existe la configuración PostgreSQL de MAININ."
  exit 1
fi
set -a
# shellcheck disable=SC1090
source "$ENV_FILE"
set +a
PREFIX="$(brew --prefix postgresql@16)"
export PATH="$PREFIX/bin:$PATH"
STAMP="$(date +%Y%m%d_%H%M%S)"
TARGET="$DATA_DIR/backups/mainin_postgresql_$STAMP.dump"
mkdir -p "$DATA_DIR/backups"
PGPASSWORD="$MAININ_PG_PASSWORD" pg_dump \
  -h "$MAININ_PG_HOST" -p "$MAININ_PG_PORT" \
  -U "$MAININ_PG_USER" -d "$MAININ_PG_DATABASE" \
  -Fc -f "$TARGET"
pg_restore --list "$TARGET" >/dev/null
echo "RESPALDO POSTGRESQL CREADO Y VERIFICADO"
echo "$TARGET"
