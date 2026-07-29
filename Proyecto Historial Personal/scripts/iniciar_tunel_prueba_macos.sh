#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."

if [[ ! -x .venv_server/bin/python ]]; then
  echo "ERROR: No existe .venv_server."
  echo "Ejecute: bash scripts/instalar_servidor_local_macos.sh"
  exit 1
fi

.venv_server/bin/python - <<'PY'
from services.ngrok_access_manager import NgrokAccessManager

status = NgrokAccessManager.start_tunnel(wait_seconds=60)
print()
if str((status.health or {}).get("status") or "").lower() == "ok":
    print("TÚNEL HTTPS NGROK ACTIVO Y VERIFICADO")
else:
    print("TÚNEL HTTPS NGROK GENERADO")
    print("La URL fue detectada, pero la comprobación todavía no terminó.")
    print("Ejecute: bash scripts/verificar_acceso_remoto_macos.sh")
print(f"URL pública: {status.public_url}")
print(f"API local: {status.local_api_url}")
print("Aprobación de dispositivos: OBLIGATORIA")
print("PostgreSQL publicado directamente: NO")
print()
print("Esta modalidad gratuita se utilizará únicamente durante la prueba piloto.")
PY
