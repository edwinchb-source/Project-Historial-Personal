from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config.version import CENTRAL_ARCHITECTURE_VERSION, DISPLAY_VERSION, VERSION
from services.connection_config import ConnectionConfigService



def main():
    assert VERSION == "3.5.0", VERSION
    assert DISPLAY_VERSION == "Desktop 3.5 · Base central 3.0", DISPLAY_VERSION
    assert CENTRAL_ARCHITECTURE_VERSION == "3.0-alpha8", CENTRAL_ARCHITECTURE_VERSION

    required = (
        ROOT / "server" / "snapshot_service.py",
        ROOT / "server" / "backup_service.py",
        ROOT / "services" / "central_mirror.py",
        ROOT / "scripts" / "actualizar_etapa8_postgresql_macos.sh",
        ROOT / "tests" / "test_arquitectura_central_3_0_etapa_8.py",
        ROOT / "ARQUITECTURA_CENTRAL_3_0_ETAPA_8.md",
    )
    missing = [str(path.relative_to(ROOT)) for path in required if not path.is_file()]
    assert not missing, "Archivos faltantes: " + ", ".join(missing)

    principal = (ROOT / "views" / "principal.py").read_text(encoding="utf-8")
    for module in (
        "importacion", "cuadrilla", "consultas", "ranking", "recomendador",
        "calidad_datos", "reportes", "backup",
    ):
        assert f'"{module}"' in principal, f"Módulo central no habilitado: {module}"

    mirror = (ROOT / "services" / "central_mirror.py").read_text(encoding="utf-8")
    assert "MAININ_WORKFORCE_DATABASE_PATH" in mirror
    assert "derived_snapshot" in mirror
    assert "database/dbhistorial.db" in mirror  # documentación de la protección

    config = ConnectionConfigService.configure_local()
    assert config.is_local

    print("Verificación de Arquitectura Central 3.0 Etapa 8: OK")
    print(f"Versión Desktop: {VERSION}")
    print(f"Versión visible: {DISPLAY_VERSION}")
    print(f"API central: {CENTRAL_ARCHITECTURE_VERSION}")
    print("Módulos derivados centrales: habilitados en solo lectura")
    print("Modo operativo después de verificar: LOCAL")
    print("Migración PostgreSQL adicional: NO requerida")
    print("Publicación en internet: NO")


if __name__ == "__main__":
    main()
