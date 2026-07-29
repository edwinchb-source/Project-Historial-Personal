#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "ERROR: Este instalador corresponde a macOS."
  exit 1
fi

PYTHON_BIN="${PYTHON_BIN:-python3}"
"$PYTHON_BIN" -m venv .venv_server
source .venv_server/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-server.txt
python -m compileall -q server services scripts
python -m unittest tests.test_servidor_central_3_0 tests.test_arquitectura_central_3_0_etapa_5 -v

echo
echo "DEPENDENCIAS DEL SERVIDOR LOCAL INSTALADAS"
echo "Entorno: .venv_server"
echo "API prevista: http://127.0.0.1:8765"
echo "No se publicó ningún servicio en internet."
echo
echo "Siguiente paso:"
echo "bash scripts/preparar_base_central_prueba_macos.sh"
