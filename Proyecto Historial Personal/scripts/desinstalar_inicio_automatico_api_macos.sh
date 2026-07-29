#!/usr/bin/env bash
set -Eeuo pipefail
PLIST="$HOME/Library/LaunchAgents/pe.mainin.workforce.api.plist"
launchctl bootout "gui/$(id -u)" "$PLIST" >/dev/null 2>&1 || true
rm -f "$PLIST"
echo "INICIO AUTOMÁTICO DE API DESINSTALADO"
