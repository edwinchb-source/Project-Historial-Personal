#!/usr/bin/env bash
set -Eeuo pipefail
PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJECT_ROOT"

SERVER_DIR="$HOME/Library/Application Support/MAININ Workforce Planner/server"
ENV_FILE="$SERVER_DIR/postgresql.env"
REMOTE_ENV="$SERVER_DIR/remote_server.env"
PID_FILE="$SERVER_DIR/server.pid"
mkdir -p "$SERVER_DIR"

if [[ ! -x "$PROJECT_ROOT/.venv_server/bin/python" ]]; then
  echo "No existe .venv_server/bin/python" >&2
  exit 1
fi
if [[ ! -f "$ENV_FILE" ]]; then
  echo "No existe postgresql.env" >&2
  exit 1
fi

set -a
# shellcheck disable=SC1090
source "$ENV_FILE"
if [[ -f "$REMOTE_ENV" ]]; then
  # shellcheck disable=SC1090
  source "$REMOTE_ENV"
fi
set +a

export MAININ_SERVER_DATA_DIR="$SERVER_DIR"
export MAININ_SERVER_HOST="127.0.0.1"
export MAININ_SERVER_PORT="8765"
export MAININ_LEGACY_SQLITE_PATH="$PROJECT_ROOT/database/dbhistorial.db"

cleanup() {
  rm -f "$PID_FILE"
}
trap cleanup EXIT INT TERM

echo $$ > "$PID_FILE"
exec "$PROJECT_ROOT/.venv_server/bin/python" -m uvicorn server.app:app \
  --host 127.0.0.1 --port 8765
