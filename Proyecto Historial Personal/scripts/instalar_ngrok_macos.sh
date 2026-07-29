#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."

eval "$(/opt/homebrew/bin/brew shellenv zsh)" 2>/dev/null || true

if command -v ngrok >/dev/null 2>&1; then
  echo "ngrok ya está instalado: $(ngrok version)"
else
  if ! command -v brew >/dev/null 2>&1; then
    echo "ERROR: Homebrew no está disponible."
    exit 1
  fi
  echo "Instalando ngrok mediante Homebrew..."
  brew install ngrok
fi

ngrok version
if ngrok config check >/dev/null 2>&1; then
  echo "Configuración ngrok: VÁLIDA"
else
  echo "ADVERTENCIA: falta registrar o validar el authtoken de ngrok."
  echo "Use el comando mostrado en el panel de ngrok: ngrok config add-authtoken <TOKEN>"
  exit 2
fi
