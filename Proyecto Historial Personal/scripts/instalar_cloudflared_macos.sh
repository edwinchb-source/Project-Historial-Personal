#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "ERROR: Este instalador corresponde a macOS."
  exit 1
fi

if [[ -x /opt/homebrew/bin/brew ]]; then
  eval "$(/opt/homebrew/bin/brew shellenv zsh)"
elif [[ -x /usr/local/bin/brew ]]; then
  eval "$(/usr/local/bin/brew shellenv zsh)"
fi

if ! command -v brew >/dev/null 2>&1; then
  echo "ERROR: Homebrew no está disponible."
  exit 1
fi

if command -v cloudflared >/dev/null 2>&1; then
  echo "cloudflared ya está instalado: $(cloudflared --version)"
else
  echo "Instalando cloudflared mediante Homebrew..."
  brew install cloudflared
fi

cloudflared --version

echo
echo "CLOUDFLARED INSTALADO CORRECTAMENTE"
echo "La instalación no publicó ningún servicio en internet."
echo "Siguiente paso: bash scripts/iniciar_tunel_prueba_macos.sh"
