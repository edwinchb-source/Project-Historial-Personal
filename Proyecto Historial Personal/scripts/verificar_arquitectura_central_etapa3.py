from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_constant(path: Path, name: str):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == name:
                    return ast.literal_eval(node.value)
    raise RuntimeError(f"No se encontró {name} en {path}")


def exigir(ruta: str) -> Path:
    archivo = ROOT / ruta
    if not archivo.exists():
        raise SystemExit(f"ERROR: falta {ruta}")
    return archivo


def exigir_texto(ruta: str, textos: tuple[str, ...]) -> None:
    contenido = exigir(ruta).read_text(encoding="utf-8")
    for texto in textos:
        if texto not in contenido:
            raise SystemExit(f"ERROR: {ruta} no contiene {texto!r}")


def main() -> int:
    version = read_constant(ROOT / "config" / "version.py", "VERSION")
    visible = read_constant(ROOT / "config" / "version.py", "DISPLAY_VERSION")
    architecture = read_constant(
        ROOT / "config" / "version.py", "CENTRAL_ARCHITECTURE_VERSION"
    )
    api_version = read_constant(ROOT / "server" / "__init__.py", "SERVER_API_VERSION")

    if version != "3.0.0":
        raise SystemExit(f"ERROR: versión inesperada: {version}")
    if architecture != "3.0-alpha3" or api_version != "3.0-alpha3":
        raise SystemExit(
            f"ERROR: arquitectura incompleta: central={architecture}, api={api_version}"
        )

    exigir_texto(
        "server/models.py",
        (
            "class CentralProject",
            "class CentralCollaborator",
            "class CentralParticipation",
            "class CentralCertificationType",
            "class CentralCollaboratorCertification",
        ),
    )
    exigir_texto(
        "server/app.py",
        (
            '"/api/v1/projects"',
            '"/api/v1/collaborators"',
            '"/api/v1/participations"',
            '"/api/v1/certification-types"',
            '"/api/v1/certifications"',
        ),
    )
    exigir_texto(
        "server/migration.py",
        (
            '"Proyecto": CentralProject',
            '"Colaborador": CentralCollaborator',
            '"ParticipacionProyecto": CentralParticipation',
            '"TipoCertificacion": CentralCertificationType',
            '"CertificacionColaborador": CentralCollaboratorCertification',
            "total_skipped",
        ),
    )
    exigir("server/workforce_service.py")
    exigir("tests/test_arquitectura_central_3_0_etapa_3.py")
    exigir("ARQUITECTURA_CENTRAL_3_0_ETAPA_3.md")

    config_source = exigir("config/conexion_central.json").read_text(encoding="utf-8")
    if '"mode": "LOCAL"' not in config_source:
        raise SystemExit("ERROR: el parche no conserva el modo LOCAL")

    print("Verificación de Arquitectura Central 3.0 Etapa 3: OK")
    print(f"Versión Desktop: {version}")
    print(f"Versión visible: {visible}")
    print("API central: 3.0-alpha3")
    print("Núcleo API: proyectos, colaboradores, experiencias y certificaciones")
    print("Modo operativo: LOCAL conservado")
    print("Migración real: NO ejecutada")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
