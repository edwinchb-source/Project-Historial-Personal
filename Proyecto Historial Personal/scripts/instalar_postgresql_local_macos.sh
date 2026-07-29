#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "ERROR: Este instalador corresponde a macOS."
  exit 1
fi

if ! command -v brew >/dev/null 2>&1; then
  echo "ERROR: Homebrew no está instalado."
  echo "Instálelo desde https://brew.sh y vuelva a ejecutar este script."
  exit 2
fi

FORMULA="postgresql@16"
if ! brew list --versions "$FORMULA" >/dev/null 2>&1; then
  echo "Instalando $FORMULA..."
  brew install "$FORMULA"
else
  echo "$FORMULA ya está instalado."
fi

PREFIX="$(brew --prefix "$FORMULA")"
export PATH="$PREFIX/bin:$PATH"

brew services start "$FORMULA" >/dev/null

echo "Esperando a PostgreSQL..."
for _ in {1..40}; do
  if pg_isready -h 127.0.0.1 -p 5432 >/dev/null 2>&1; then
    break
  fi
  sleep 0.5
done
if ! pg_isready -h 127.0.0.1 -p 5432 >/dev/null 2>&1; then
  echo "ERROR: PostgreSQL no respondió en 127.0.0.1:5432."
  exit 3
fi

DATA_DIR="$HOME/Library/Application Support/MAININ Workforce Planner/server"
ENV_FILE="$DATA_DIR/postgresql.env"
mkdir -p "$DATA_DIR/backups"

PG_USER="mainin_app"
PG_DATABASE="mainin_workforce"
PG_HOST="127.0.0.1"
PG_PORT="5432"
PG_PASSWORD=""

if [[ -f "$ENV_FILE" ]]; then
  PG_PASSWORD="$(grep '^MAININ_PG_PASSWORD=' "$ENV_FILE" | head -1 | cut -d= -f2- || true)"
fi
if [[ -z "$PG_PASSWORD" ]]; then
  PG_PASSWORD="$(python3 - <<'PY'
import secrets
print(secrets.token_urlsafe(32))
PY
)"
fi

if [[ "$(psql -d postgres -tAc "SELECT 1 FROM pg_roles WHERE rolname='$PG_USER'" | tr -d '[:space:]')" != "1" ]]; then
  psql -v ON_ERROR_STOP=1 -d postgres -c "CREATE ROLE $PG_USER LOGIN PASSWORD '$PG_PASSWORD';" >/dev/null
else
  psql -v ON_ERROR_STOP=1 -d postgres -c "ALTER ROLE $PG_USER WITH LOGIN PASSWORD '$PG_PASSWORD';" >/dev/null
fi

if [[ "$(psql -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='$PG_DATABASE'" | tr -d '[:space:]')" != "1" ]]; then
  createdb -O "$PG_USER" "$PG_DATABASE"
else
  psql -v ON_ERROR_STOP=1 -d postgres -c "ALTER DATABASE $PG_DATABASE OWNER TO $PG_USER;" >/dev/null
fi

PGPASSWORD="$PG_PASSWORD" psql -v ON_ERROR_STOP=1 \
  -h "$PG_HOST" -p "$PG_PORT" -U "$PG_USER" -d "$PG_DATABASE" \
  -c "SELECT 1" >/dev/null

cat > "$ENV_FILE" <<EOF
# MAININ Workforce Planner - PostgreSQL local
# Archivo confidencial. No compartir ni subir al repositorio.
MAININ_DATABASE_URL=postgresql+psycopg://$PG_USER:$PG_PASSWORD@$PG_HOST:$PG_PORT/$PG_DATABASE
MAININ_PG_HOST=$PG_HOST
MAININ_PG_PORT=$PG_PORT
MAININ_PG_DATABASE=$PG_DATABASE
MAININ_PG_USER=$PG_USER
MAININ_PG_PASSWORD=$PG_PASSWORD
EOF
chmod 600 "$ENV_FILE"

if [[ -x .venv_server/bin/python ]]; then
  .venv_server/bin/python - <<'PY'
from services.postgresql_local_manager import PostgreSQLLocalManager
status = PostgreSQLLocalManager.status()
assert status.installed, status
assert status.configured, status
assert status.connection_ok, status
print("Verificación Python/SQLAlchemy: OK")
PY
else
  echo "ADVERTENCIA: .venv_server no existe todavía. La conexión PostgreSQL quedó configurada."
fi

echo
echo "POSTGRESQL LOCAL INSTALADO Y CONFIGURADO"
echo "Motor: PostgreSQL 16"
echo "Servidor: 127.0.0.1:5432"
echo "Base: $PG_DATABASE"
echo "Usuario de aplicación: $PG_USER"
echo "Credenciales protegidas: $ENV_FILE"
echo "Acceso desde internet: NO"
echo
echo "Siguiente paso:"
echo "bash scripts/migrar_a_postgresql_local_macos.sh"
