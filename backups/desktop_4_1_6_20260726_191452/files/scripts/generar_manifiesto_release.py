from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

# Cuando Python ejecuta directamente un archivo dentro de ``scripts``, agrega
# esa carpeta —no la raíz del proyecto— a sys.path. Resolver la raíz desde la
# ubicación real del archivo hace que el generador funcione sin depender del
# directorio actual ni de una variable PYTHONPATH configurada en el equipo.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config.version import APP_NAME, BUILD_DATE, DISPLAY_VERSION, VERSION


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--platform", required=True)
    parser.add_argument("--architecture", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("artifacts", nargs="+")
    args = parser.parse_args()

    artifacts = []
    for raw_path in args.artifacts:
        path = Path(raw_path).expanduser().resolve()
        if not path.is_file():
            raise SystemExit(f"El artefacto no existe: {path}")
        artifacts.append(
            {
                "name": path.name,
                "size_bytes": path.stat().st_size,
                "sha256": sha256(path),
            }
        )

    manifest = {
        "schema": "mainin-desktop-release-1",
        "application": APP_NAME,
        "version": VERSION,
        "display_version": DISPLAY_VERSION,
        "build_date": BUILD_DATE,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "platform": args.platform,
        "architecture": args.architecture,
        "artifacts": artifacts,
        "preserves_user_data": True,
        "central_database": "PostgreSQL mediante API",
    }
    output = Path(args.output).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(output)


if __name__ == "__main__":
    main()
