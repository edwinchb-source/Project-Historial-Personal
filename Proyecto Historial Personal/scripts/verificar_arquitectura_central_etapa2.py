from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = (
    "server/app.py",
    "server/models.py",
    "server/schemas.py",
    "server/auth_provider.py",
    "server/catalog_service.py",
    "server/migration.py",
    "scripts/migrar_sqlite_a_central.py",
    "services/api_client.py",
    "ARQUITECTURA_CENTRAL_3_0_ETAPA_2.md",
)


def read_constant(path: Path, name: str):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == name:
                    return ast.literal_eval(node.value)
    raise RuntimeError(f"No se encontró {name} en {path}")


def main() -> int:
    missing = [item for item in REQUIRED if not (ROOT / item).exists()]
    if missing:
        raise SystemExit("Faltan archivos: " + ", ".join(missing))

    version = read_constant(ROOT / "config" / "version.py", "VERSION")
    architecture = read_constant(
        ROOT / "config" / "version.py", "CENTRAL_ARCHITECTURE_VERSION"
    )
    api_version = read_constant(ROOT / "server" / "__init__.py", "SERVER_API_VERSION")

    if version != "2.9.0":
        raise SystemExit(f"Versión inesperada: {version}")
    if architecture != "3.0-alpha2" or api_version != "3.0-alpha2":
        raise SystemExit(
            f"Arquitectura incompleta: central={architecture}, api={api_version}"
        )

    source = (ROOT / "server" / "app.py").read_text(encoding="utf-8")
    routes = (
        "/api/v1/catalogs/clientes",
        "/api/v1/catalogs/unidades",
        "/api/v1/catalogs/contratos",
        "/api/v1/catalogs/especialidades",
        "/api/v1/catalogs/cargos",
        "/api/v1/security/users",
        "/api/v1/security/roles",
    )
    absent = [route for route in routes if route not in source]
    if absent:
        raise SystemExit("Endpoints ausentes: " + ", ".join(absent))

    print("Verificación de Arquitectura Central 3.0 Etapa 2: OK")
    print("Versión Desktop: 2.9.0")
    print("API central: 3.0-alpha2")
    print("Catálogos API: clientes, unidades, contratos, especialidades y cargos")
    print("Modo operativo: LOCAL conservado")
    print("Migración real: NO ejecutada")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
