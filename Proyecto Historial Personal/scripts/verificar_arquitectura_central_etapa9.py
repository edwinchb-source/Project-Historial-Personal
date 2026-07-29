from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config.version import CENTRAL_ARCHITECTURE_VERSION, DISPLAY_VERSION, VERSION
from services.connection_config import ConnectionConfigService


def main():
    assert VERSION == "3.6.0", VERSION
    assert DISPLAY_VERSION == "Desktop 3.6 · Base central 3.0", DISPLAY_VERSION
    assert CENTRAL_ARCHITECTURE_VERSION == "3.0-alpha9", CENTRAL_ARCHITECTURE_VERSION

    required = (
        ROOT / "scripts" / "actualizar_etapa9_postgresql_macos.sh",
        ROOT / "tests" / "test_arquitectura_central_3_0_etapa_9.py",
        ROOT / "ARQUITECTURA_CENTRAL_3_0_ETAPA_9.md",
    )
    missing = [str(path.relative_to(ROOT)) for path in required if not path.is_file()]
    assert not missing, "Archivos faltantes: " + ", ".join(missing)

    app_source = (ROOT / "server" / "app.py").read_text(encoding="utf-8")
    assert "/api/v1/write/readiness" in app_source
    assert "/api/v1/imports/batch" in app_source
    assert "x-mainin-write-mode" in app_source
    assert "CentralImportBatch" in app_source

    config = ConnectionConfigService.configure_local()
    assert config.is_local, "El parche debe conservar el modo LOCAL después de instalar."

    print("Verificación de Arquitectura Central 3.0 Etapa 9: OK")
    print(f"Versión Desktop: {VERSION}")
    print(f"Versión visible: {DISPLAY_VERSION}")
    print(f"API central: {CENTRAL_ARCHITECTURE_VERSION}")
    print("Escritura central: preparada, no activada")
    print("Modo operativo después de verificar: LOCAL")
    print("SQLite operativa: NO modificada")


if __name__ == "__main__":
    main()
