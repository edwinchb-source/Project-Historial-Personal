#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
PYTHON_BIN="${PYTHON_BIN:-python3}"

"$PYTHON_BIN" -m venv .venv_server
source .venv_server/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-server.txt
python -m unittest tests.test_servidor_central_3_0 -v

echo
echo "SERVIDOR CENTRAL 3.0 - DEPENDENCIAS INSTALADAS"
echo "Todavía no se ha publicado el servidor en internet."
echo "Inicio local: bash scripts/iniciar_servidor_macos.sh"
