from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from config.version import CENTRAL_ARCHITECTURE_VERSION, DISPLAY_VERSION, VERSION
from services.local_server_manager import LocalServerManager
from services.postgresql_local_manager import PostgreSQLLocalManager


class ArquitecturaCentralEtapa6Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.env = patch.dict(
            os.environ,
            {
                "MAININ_SERVER_DATA_DIR": str(self.root / "server"),
                "MAININ_WORKFORCE_DATA_DIR": str(self.root / "desktop"),
            },
            clear=False,
        )
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def test_version_etapa6(self):
        self.assertEqual(VERSION, "4.0.0")
        self.assertEqual(DISPLAY_VERSION, "Desktop 4.0 · Alineado con Web/PWA 5.0")
        self.assertEqual(CENTRAL_ARCHITECTURE_VERSION, "3.0-alpha11")

    def test_env_postgresql_se_lee_sin_exponer_password(self):
        env_file = PostgreSQLLocalManager.env_file()
        env_file.parent.mkdir(parents=True, exist_ok=True)
        env_file.write_text(
            "\n".join(
                [
                    "MAININ_DATABASE_URL=postgresql+psycopg://mainin_app:secreto@127.0.0.1:5432/mainin_workforce",
                    "MAININ_PG_HOST=127.0.0.1",
                    "MAININ_PG_PORT=5432",
                    "MAININ_PG_DATABASE=mainin_workforce",
                    "MAININ_PG_USER=mainin_app",
                    "MAININ_PG_PASSWORD=secreto",
                ]
            ),
            encoding="utf-8",
        )
        values = PostgreSQLLocalManager.load_env()
        self.assertEqual(values["MAININ_PG_USER"], "mainin_app")
        self.assertEqual(LocalServerManager.database_backend(), "postgresql")
        self.assertNotIn("secreto", LocalServerManager.database_description())

    def test_sin_env_conserva_sqlite_transicion(self):
        self.assertEqual(LocalServerManager.database_backend(), "sqlite")
        self.assertEqual(
            LocalServerManager._environment()["MAININ_DATABASE_URL"],
            f"sqlite:///{LocalServerManager.database_file().as_posix()}",
        )

    def test_environment_prioritiza_postgresql_configurado(self):
        env_file = PostgreSQLLocalManager.env_file()
        env_file.parent.mkdir(parents=True, exist_ok=True)
        url = "postgresql+psycopg://mainin_app:clave@127.0.0.1:5432/mainin_workforce"
        env_file.write_text(f"MAININ_DATABASE_URL={url}\n", encoding="utf-8")
        self.assertEqual(LocalServerManager._environment()["MAININ_DATABASE_URL"], url)

    def test_scripts_etapa6_existen(self):
        root = Path(__file__).resolve().parents[1]
        for name in (
            "instalar_postgresql_local_macos.sh",
            "verificar_postgresql_local_macos.sh",
            "migrar_a_postgresql_local_macos.sh",
            "crear_respaldo_postgresql_macos.sh",
        ):
            self.assertTrue((root / "scripts" / name).is_file(), name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
