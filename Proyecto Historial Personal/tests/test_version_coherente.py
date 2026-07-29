"""La versión se declara en varios sitios; aquí se verifica que coincidan.

Reemplaza a las comprobaciones que cada entrega dejaba fijando el número del
momento (``assertEqual(VERSION, "4.0.0")``). Aquellas dejaban de verificar nada
en cuanto subía la versión y solo generaban ruido. Estas, en cambio, siguen
siendo válidas en cualquier versión futura: lo que comprueban es que
config/version.py y los archivos de empaquetado no se desincronicen, que es el
error que de verdad ocurre al preparar una entrega.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from config.version import (
    API_APP_VERSION,
    APP_NAME,
    DISPLAY_VERSION,
    VERSION,
)

RAIZ = Path(__file__).resolve().parents[1]

# El servidor rechaza device.app_version por encima de este límite; está
# declarado en server/schemas.py como Field(max_length=40).
LIMITE_APP_VERSION = 40


class VersionCoherenteTests(unittest.TestCase):
    def test_formato_de_version(self):
        self.assertRegex(
            VERSION,
            r"^\d+\.\d+\.\d+$",
            "VERSION debe seguir el formato MAYOR.MENOR.PARCHE.",
        )

    def test_display_version_incluye_la_version(self):
        self.assertIn(
            VERSION,
            DISPLAY_VERSION,
            "DISPLAY_VERSION debe mencionar la versión que realmente se publica.",
        )

    def test_api_app_version_respeta_el_contrato_del_servidor(self):
        # Este es el error concreto que el comentario de config/version.py
        # advierte: reutilizar DISPLAY_VERSION aquí produce un 422 del servidor.
        self.assertLessEqual(
            len(API_APP_VERSION),
            LIMITE_APP_VERSION,
            f"API_APP_VERSION excede {LIMITE_APP_VERSION} caracteres y el "
            f"servidor la rechazaría: {API_APP_VERSION!r}",
        )
        self.assertIn(VERSION, API_APP_VERSION)

    def test_limite_declarado_coincide_con_el_del_servidor(self):
        esquemas = (RAIZ / "server" / "schemas.py").read_text(encoding="utf-8")
        self.assertIn(
            f"max_length={LIMITE_APP_VERSION}",
            esquemas,
            "El límite que asume esta prueba ya no es el del servidor.",
        )

    def test_version_info_de_windows_coincide(self):
        texto = (RAIZ / "packaging" / "version_info.txt").read_text(
            encoding="utf-8",
        )
        mayor, menor, parche = VERSION.split(".")
        tupla = f"({mayor}, {menor}, {parche}, 0)"

        self.assertIn(f"filevers={tupla}", texto)
        self.assertIn(f"prodvers={tupla}", texto)
        self.assertIn(f"u'{VERSION}'", texto)
        self.assertIn(APP_NAME, texto)

    def test_spec_de_pyinstaller_coincide(self):
        texto = (RAIZ / "packaging" / "mainin_workforce_planner.spec").read_text(
            encoding="utf-8",
        )
        self.assertIn(f'"CFBundleShortVersionString": "{VERSION}"', texto)
        self.assertIn(f'"CFBundleVersion": "{VERSION}"', texto)

    def test_instalador_de_windows_coincide(self):
        texto = (RAIZ / "INSTALAR_WINDOWS.bat").read_text(encoding="utf-8")
        self.assertIn(VERSION, texto)

    def test_ninguna_version_ajena_en_el_empaquetado(self):
        """Detecta números de versión olvidados de entregas anteriores."""

        patron = re.compile(r"\b\d+\.\d+\.\d+\b")
        for relativa in (
            "packaging/version_info.txt",
            "packaging/mainin_workforce_planner.spec",
        ):
            texto = (RAIZ / relativa).read_text(encoding="utf-8")
            ajenas = {v for v in patron.findall(texto) if v != VERSION}
            self.assertEqual(
                ajenas,
                set(),
                f"{relativa} declara versiones distintas de {VERSION}: {ajenas}",
            )


if __name__ == "__main__":
    unittest.main()
