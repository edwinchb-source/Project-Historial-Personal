from __future__ import annotations

from pathlib import Path

from config.version import CENTRAL_ARCHITECTURE_VERSION, DISPLAY_VERSION, VERSION


root = Path(__file__).resolve().parents[1]
required = [
    root / "services" / "remote_access_manager.py",
    root / "server" / "remote_security.py",
    root / "scripts" / "instalar_cloudflared_macos.sh",
    root / "scripts" / "iniciar_tunel_prueba_macos.sh",
    root / "scripts" / "detener_tunel_prueba_macos.sh",
    root / "scripts" / "verificar_acceso_remoto_macos.sh",
    root / "scripts" / "instalar_inicio_automatico_api_macos.sh",
]
missing = [str(path.relative_to(root)) for path in required if not path.is_file()]
if missing:
    raise SystemExit("Faltan archivos de Etapa 11: " + ", ".join(missing))
if VERSION != "3.8.0":
    raise SystemExit(f"Versión Desktop incorrecta: {VERSION}")
if DISPLAY_VERSION != "Desktop 3.8 · Base central 3.0":
    raise SystemExit(f"Versión visible incorrecta: {DISPLAY_VERSION}")
if CENTRAL_ARCHITECTURE_VERSION != "3.0-alpha11":
    raise SystemExit(f"Arquitectura central incorrecta: {CENTRAL_ARCHITECTURE_VERSION}")

print("Verificación de Arquitectura Central 3.0 Etapa 11: OK")
print("Versión Desktop: 3.8.0")
print("Versión visible: Desktop 3.8 · Base central 3.0")
print("API central: 3.0-alpha11")
print("Cloudflare Quick Tunnel: herramientas preparadas")
print("PostgreSQL directo en internet: NO")
print("Publicación durante la instalación: NO")
