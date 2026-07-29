from __future__ import annotations

import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from services.password_service import PasswordService

try:
    from fastapi.testclient import TestClient
    from sqlalchemy import select

    SERVER_DEPS = True
except ImportError:
    SERVER_DEPS = False


class DespliegueLimpio384SourceTests(unittest.TestCase):
    def test_codigo_no_confia_en_identidad_copiada(self):
        root = Path(__file__).resolve().parents[1]
        source = (
            root / "services" / "connection_config.py"
        ).read_text(encoding="utf-8")
        self.assertIn("_identity_matches_current_device", source)
        self.assertIn("uuid.uuid4()", source)

    def test_instalador_configura_modo_remoto_sin_parche_manual(self):
        root = Path(__file__).resolve().parents[1]
        installer = (root / "INSTALAR_WINDOWS.bat").read_text(
            encoding="utf-8",
        )
        requirements = (root / "requirements.txt").read_text(
            encoding="utf-8",
        )
        self.assertIn("Desktop 4.1.1", installer)
        self.assertIn("configurar_cliente_remoto.py", installer)
        self.assertIn("auction-retype-glancing.ngrok-free.dev", installer)
        self.assertIn("truststore", requirements)

    def test_identidad_heredada_de_otra_computadora_se_regenera(self):
        from services import connection_config as module
        from services.connection_config import ConnectionConfigService

        with tempfile.TemporaryDirectory() as temporal, patch.dict(
            os.environ,
            {"MAININ_WORKFORCE_DATA_DIR": temporal},
            clear=False,
        ), patch.object(
            module.platform,
            "system",
            return_value="Windows",
        ), patch.object(
            module.platform,
            "node",
            return_value="LAPTOP-NUEVA",
        ), patch.object(
            module.platform,
            "platform",
            return_value="Windows-11",
        ):
            config_dir = Path(temporal) / "config"
            config_dir.mkdir(parents=True)
            inherited_code = "MAININ-IDENTIDAD-HEREDADA"
            (config_dir / "conexion_central.json").write_text(
                json.dumps(
                    {
                        "mode": "REMOTE",
                        "api_url": (
                            "https://auction-retype-glancing."
                            "ngrok-free.dev"
                        ),
                        "timeout_seconds": 15,
                        "device_code": inherited_code,
                        "device_name": "EQUIPO-LINUX",
                        "operating_system": "Linux-6.12",
                    }
                ),
                encoding="utf-8",
            )

            config = ConnectionConfigService.load()
            self.assertNotEqual(config.device_code, inherited_code)
            self.assertEqual(config.device_name, "LAPTOP-NUEVA")
            self.assertEqual(config.operating_system, "Windows-11")

            persistent_code = config.device_code
            reloaded = ConnectionConfigService.load()
            self.assertEqual(reloaded.device_code, persistent_code)


@unittest.skipUnless(SERVER_DEPS, "Dependencias de servidor no instaladas")
class RegistroPendiente384ServerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.legacy = self.root / "legacy.db"
        self._create_legacy()
        self.env = patch.dict(
            os.environ,
            {
                "MAININ_SERVER_DATA_DIR": str(self.root / "server"),
                "MAININ_LEGACY_SQLITE_PATH": str(self.legacy),
                "MAININ_DATABASE_URL": (
                    f"sqlite:///{(self.root / 'central.db').as_posix()}"
                ),
                "MAININ_JWT_SECRET": "p" * 64,
                "MAININ_REQUIRE_APPROVED_DEVICES": "true",
            },
            clear=False,
        )
        self.env.start()

        from server.app import create_app
        from server.settings import ServerSettings

        self.app = create_app(
            ServerSettings.load(data_dir=self.root / "server")
        )
        self.client = TestClient(self.app)

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def _create_legacy(self):
        password_hash = PasswordService.generar_hash("ClaveSegura123")
        with sqlite3.connect(self.legacy) as con:
            con.executescript(
                """
                CREATE TABLE Usuario(
                    idUsuario INTEGER PRIMARY KEY,
                    usuario TEXT UNIQUE,
                    passwordHash TEXT,
                    nombres TEXT,
                    apellidos TEXT,
                    correo TEXT,
                    estado TEXT
                );
                CREATE TABLE Rol(idRol INTEGER PRIMARY KEY, codigo TEXT);
                CREATE TABLE UsuarioRol(idUsuario INTEGER, idRol INTEGER);
                CREATE TABLE Permiso(
                    idPermiso INTEGER PRIMARY KEY,
                    codigo TEXT,
                    estado TEXT
                );
                CREATE TABLE RolPermiso(idRol INTEGER, idPermiso INTEGER);
                """
            )
            con.execute(
                """
                INSERT INTO Usuario
                VALUES (1, 'admin', ?, 'Edwin', 'Prueba', '', 'ACTIVO')
                """,
                (password_hash,),
            )
            con.execute("INSERT INTO Rol VALUES (1, 'ADMINISTRADOR')")
            con.execute("INSERT INTO UsuarioRol VALUES (1, 1)")
            con.execute(
                "INSERT INTO Permiso VALUES (1, 'SISTEMA.ADMIN', 'ACTIVO')"
            )
            con.execute("INSERT INTO RolPermiso VALUES (1, 1)")

    @staticmethod
    def _payload():
        return {
            "username": "admin",
            "password": "ClaveSegura123",
            "device": {
                "code": "MAININ-WINDOWS-NUEVO-384",
                "name": "LAPTOP-PILOTO",
                "operating_system": "Windows-11",
                "app_version": "Desktop 4.0",
            },
        }

    def test_403_conserva_dispositivo_hasta_su_autorizacion(self):
        from server.models import Device

        first_login = self.client.post(
            "/api/v1/auth/login",
            json=self._payload(),
        )
        self.assertEqual(first_login.status_code, 403, first_login.text)

        with self.app.state.central_db.session() as db:
            device = db.scalar(
                select(Device).where(
                    Device.device_code == "MAININ-WINDOWS-NUEVO-384"
                )
            )
            self.assertIsNotNone(device)
            self.assertEqual(device.status, "PENDIENTE")
            device.status = "AUTORIZADO"

        second_login = self.client.post(
            "/api/v1/auth/login",
            json=self._payload(),
        )
        self.assertEqual(second_login.status_code, 200, second_login.text)
        self.assertEqual(
            second_login.json()["device_status"],
            "AUTORIZADO",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
