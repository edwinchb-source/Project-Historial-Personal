#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."

PROJECT_ROOT="$(pwd)"
PLIST="$HOME/Library/LaunchAgents/pe.mainin.workforce.api.plist"
LOG_DIR="$HOME/Library/Application Support/MAININ Workforce Planner/server"
mkdir -p "$HOME/Library/LaunchAgents" "$LOG_DIR"

if [[ ! -x "$PROJECT_ROOT/.venv_server/bin/python" ]]; then
  echo "ERROR: No existe .venv_server."
  exit 1
fi
if [[ ! -f "$LOG_DIR/postgresql.env" ]]; then
  echo "ERROR: PostgreSQL MAININ no está configurado."
  exit 1
fi

cat > "$PLIST" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>pe.mainin.workforce.api</string>
  <key>ProgramArguments</key>
  <array>
    <string>/bin/bash</string>
    <string>$PROJECT_ROOT/scripts/ejecutar_api_inicio_macos.sh</string>
  </array>
  <key>WorkingDirectory</key>
  <string>$PROJECT_ROOT</string>
  <key>RunAtLoad</key>
  <true/>
  <key>StandardOutPath</key>
  <string>$LOG_DIR/api_launchagent.out.log</string>
  <key>StandardErrorPath</key>
  <string>$LOG_DIR/api_launchagent.err.log</string>
</dict>
</plist>
PLIST

chmod 600 "$PLIST"
launchctl bootout "gui/$(id -u)" "$PLIST" >/dev/null 2>&1 || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
launchctl kickstart -k "gui/$(id -u)/pe.mainin.workforce.api"

sleep 3
if curl -fsS http://127.0.0.1:8765/api/v1/health >/dev/null; then
  echo "INICIO AUTOMÁTICO DE API INSTALADO"
  echo "La API se iniciará cuando el usuario inicie sesión en la Mac."
else
  echo "ADVERTENCIA: LaunchAgent instalado, pero la API aún no respondió."
  echo "Revise: $LOG_DIR/api_launchagent.err.log"
fi
