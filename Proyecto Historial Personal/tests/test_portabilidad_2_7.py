import os
import tempfile
import unittest
from pathlib import Path

from services.runtime_paths import database_path, preparar_entorno


class Portabilidad27Tests(unittest.TestCase):
    def test_entorno_escribible_y_base_preparada(self):
        anterior = os.environ.get("MAININ_WORKFORCE_DATA_DIR")
        with tempfile.TemporaryDirectory() as temporal:
            os.environ["MAININ_WORKFORCE_DATA_DIR"] = temporal
            try:
                rutas = preparar_entorno()
                esperado = Path(temporal).expanduser().resolve() / "database" / "dbhistorial.db"
                self.assertEqual(database_path(), esperado)
                self.assertTrue(rutas["base"].exists())
                self.assertTrue(rutas["backups"].is_dir())
                self.assertTrue(rutas["exports"].is_dir())
                self.assertTrue(rutas["logs"].is_dir())
            finally:
                if anterior is None:
                    os.environ.pop("MAININ_WORKFORCE_DATA_DIR", None)
                else:
                    os.environ["MAININ_WORKFORCE_DATA_DIR"] = anterior


if __name__ == "__main__":
    unittest.main()
