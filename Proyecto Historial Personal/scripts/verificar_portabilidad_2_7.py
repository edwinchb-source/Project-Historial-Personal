from __future__ import annotations

import os
import tempfile
from pathlib import Path

from services.runtime_paths import descripcion_entorno, preparar_entorno


def main():
    with tempfile.TemporaryDirectory(prefix="mainin_portable_") as temporal:
        anterior = os.environ.get("MAININ_WORKFORCE_DATA_DIR")
        os.environ["MAININ_WORKFORCE_DATA_DIR"] = temporal
        try:
            rutas = preparar_entorno()
            assert rutas["base"].exists(), "No se creó/copió la base de datos."
            for clave in ("database", "backups", "exports", "logs"):
                assert rutas[clave].is_dir(), f"No existe la carpeta {clave}."
            prueba = rutas["exports"] / "prueba_escritura.txt"
            prueba.write_text("OK", encoding="utf-8")
            assert prueba.read_text(encoding="utf-8") == "OK"
            print("Verificación de portabilidad: OK")
            for clave, valor in descripcion_entorno().items():
                print(f"{clave}: {valor}")
        finally:
            if anterior is None:
                os.environ.pop("MAININ_WORKFORCE_DATA_DIR", None)
            else:
                os.environ["MAININ_WORKFORCE_DATA_DIR"] = anterior


if __name__ == "__main__":
    main()
