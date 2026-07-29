"""Todo módulo importable debe poder importarse.

Esta suite existe por un caso concreto: durante la migración de los
controladores de funciones sueltas a clases, ``controllers/menu.py`` siguió
importando los nombres antiguos. El punto de entrada de consola ``app.py``
quedó roto con un ImportError inmediato y así permaneció, sin que nada lo
señalara, porque ningún módulo vivo lo importaba y la suite no se ejecutaba.

Importar no ejecuta la aplicación: ``app_desktop.py`` y ``server/app.py``
protegen su arranque tras ``if __name__ == "__main__"``, de modo que estas
pruebas no abren ninguna ventana ni levantan ningún servidor. Lo único que
verifican es que las dependencias declaradas existan de verdad.
"""

from __future__ import annotations

import importlib
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

# Paquetes cuyo contenido debe poder importarse por completo. Se excluye
# views/: construir widgets requiere un entorno gráfico que no siempre existe
# en el equipo que corre las pruebas.
PAQUETES = ("models", "controllers", "services", "reports", "utils", "config")

# Módulos que dependen de un servidor gráfico o de un sistema operativo
# concreto, y que por tanto no se pueden importar en cualquier máquina.
EXCLUIDOS: set[str] = set()


def _modulos_de(paquete: str) -> list[str]:
    return sorted(
        f"{paquete}.{ruta.stem}"
        for ruta in (RAIZ / paquete).glob("*.py")
        if ruta.stem != "__init__" and f"{paquete}.{ruta.stem}" not in EXCLUIDOS
    )


class PuntosDeEntradaTests(unittest.TestCase):
    def test_aplicacion_de_escritorio_se_importa(self):
        importlib.import_module("app_desktop")

    def test_servidor_central_se_importa(self):
        importlib.import_module("server.app")

    def test_todos_los_modulos_se_importan(self):
        for paquete in PAQUETES:
            for modulo in _modulos_de(paquete):
                with self.subTest(modulo=modulo):
                    importlib.import_module(modulo)

    def test_no_quedan_puntos_de_entrada_huerfanos(self):
        """Un script ejecutable en la raíz debe ser uno de los vigentes.

        Evita que vuelva a quedarse por ahí un arranque roto que alguien
        intente ejecutar antes de descubrir cuál es el bueno.
        """

        vigentes = {"app_desktop.py"}
        raiz = {
            ruta.name
            for ruta in RAIZ.glob("*.py")
            if "__main__" in ruta.read_text(encoding="utf-8")
        }
        self.assertEqual(
            raiz - vigentes,
            set(),
            "Hay scripts ejecutables en la raíz que no son puntos de entrada "
            "vigentes. Si son código vivo, añádalos a 'vigentes'; si no, "
            "elimínelos.",
        )


if __name__ == "__main__":
    unittest.main()
