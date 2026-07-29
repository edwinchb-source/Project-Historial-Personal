from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config.version import CENTRAL_ARCHITECTURE_VERSION, DISPLAY_VERSION, VERSION



def require(path: str, text: str | None = None) -> None:
    target = ROOT / path
    if not target.exists():
        raise SystemExit(f"Falta archivo requerido: {path}")
    if text is not None and text not in target.read_text(encoding="utf-8"):
        raise SystemExit(f"Falta validación en {path}: {text}")


if VERSION != "3.7.0":
    raise SystemExit(f"Versión inválida: {VERSION}")
if DISPLAY_VERSION != "Desktop 3.7 · Base central 3.0":
    raise SystemExit(f"Versión visible inválida: {DISPLAY_VERSION}")
if CENTRAL_ARCHITECTURE_VERSION != "3.0-alpha10":
    raise SystemExit(f"Arquitectura central inválida: {CENTRAL_ARCHITECTURE_VERSION}")

require("server/security_service.py", "No se puede desactivar ni cambiar el rol del último administrador activo")
require("server/app.py", "/api/v1/security/sessions")
require("server/app.py", "/api/v1/security/permissions")
require("views/administracion.py", "Roles y permisos")
require("views/administracion.py", "Dispositivos")
require("views/administracion.py", "Sesiones")
require("services/api_client.py", '"PUT"')
require("tests/test_arquitectura_central_3_0_etapa_10.py")

print("Verificación de Arquitectura Central 3.0 Etapa 10: OK")
print("Versión Desktop: 3.7.0")
print("Versión visible: Desktop 3.7 · Base central 3.0")
print("API central: 3.0-alpha10")
print("Administración central: usuarios, roles, permisos, dispositivos y sesiones")
print("Modo operativo después de instalar: LOCAL")
print("Publicación en internet: NO")
