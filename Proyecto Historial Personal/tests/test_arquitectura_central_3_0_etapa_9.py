from __future__ import annotations

import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from config.version import CENTRAL_ARCHITECTURE_VERSION, DISPLAY_VERSION, VERSION
from services.password_service import PasswordService

try:
    from fastapi.testclient import TestClient
    SERVER_DEPS = True
except ImportError:
    SERVER_DEPS = False


class FakeImportClient:
    access_token = "token"

    def import_central_batch(self, analysis, update_existing=False):
        return {
            "operation_id": "op-test",
            "inserted": 1,
            "updated": 0,
            "omitted": 0,
            "transaction": "COMMITTED",
        }

    def logout(self):
        return {"status": "ok"}


class ArquitecturaCentralEtapa9Tests(unittest.TestCase):
    def test_version_etapa9(self):
        self.assertEqual(VERSION, "4.0.0")
        self.assertEqual(DISPLAY_VERSION, "Desktop 4.0 · Alineado con Web/PWA 5.0")
        self.assertEqual(CENTRAL_ARCHITECTURE_VERSION, "3.0-alpha11")

    def test_modo_remoto_habilita_importacion_central(self):
        from controllers.importacion import ControllerImportacion
        from services.central_session import CentralSession

        config = SimpleNamespace(
            is_central=True,
            is_remote=True,
            allows_central_writes=True,
        )
        CentralSession.install_test_client(FakeImportClient())
        try:
            with patch(
                "controllers.importacion.ConnectionConfigService.load",
                return_value=config,
            ):
                controller = ControllerImportacion()
                self.assertTrue(controller.permite_importar)
                result = controller.importar({
                    "tipo": "COLABORADORES",
                    "total": 1,
                    "filas": [{
                        "numero_fila": 2,
                        "accion": "NUEVO",
                        "valido": True,
                        "datos": {"dni": "12345678"},
                    }],
                })
                self.assertEqual(result["insertados"], 1)
                self.assertEqual(result["transaction"], "COMMITTED")
        finally:
            CentralSession.logout()

    def test_local_server_manager_activa_remote_local(self):
        from services.local_server_manager import LocalServerManager

        status = SimpleNamespace(
            health={"status": "ok", "api_version": "3.0-alpha10"},
            database_backend="postgresql",
        )
        with patch.object(LocalServerManager, "status", return_value=status), patch(
            "services.local_server_manager.ConnectionConfigService.configure_remote"
        ) as configure:
            LocalServerManager.activate_remote_mode()
            configure.assert_called_once_with("http://127.0.0.1:8765", 8)

    def test_fuentes_incluyen_guardas_transaccionales(self):
        root = Path(__file__).resolve().parents[1]
        app = (root / "server" / "app.py").read_text(encoding="utf-8")
        self.assertIn("x-mainin-write-mode", app)
        self.assertIn("/api/v1/write/readiness", app)
        self.assertIn("/api/v1/imports/batch", app)
        self.assertIn("CentralImportBatch", app)
        self.assertIn("with_for_update", (root / "server" / "workforce_service.py").read_text(encoding="utf-8"))


@unittest.skipUnless(SERVER_DEPS, "Dependencias de servidor no instaladas")
class ArquitecturaCentralEtapa9ServerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.legacy = self.root / "legacy.db"
        self._create_legacy()
        self.env = patch.dict(os.environ, {
            "MAININ_SERVER_DATA_DIR": str(self.root / "server"),
            "MAININ_LEGACY_SQLITE_PATH": str(self.legacy),
            "MAININ_DATABASE_URL": f"sqlite:///{(self.root / 'central.db').as_posix()}",
            "MAININ_JWT_SECRET": "z" * 64,
            "MAININ_REQUIRE_APPROVED_DEVICES": "false",
        }, clear=False)
        self.env.start()
        from server.settings import ServerSettings
        from server.app import create_app
        self.client = TestClient(create_app(ServerSettings.load(data_dir=self.root / "server")))
        login = self.client.post("/api/v1/auth/login", json={
            "username": "admin",
            "password": "ClaveSegura123",
            "device": {
                "code": "MAININ-STAGE9-DEVICE",
                "name": "Equipo Stage 9",
                "operating_system": "macOS",
                "app_version": "Desktop 3.6",
            },
        })
        self.assertEqual(login.status_code, 200, login.text)
        self.headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def _create_legacy(self):
        password_hash = PasswordService.generar_hash("ClaveSegura123")
        with sqlite3.connect(self.legacy) as con:
            con.executescript('''
                CREATE TABLE Usuario(
                    idUsuario INTEGER PRIMARY KEY, usuario TEXT UNIQUE,
                    passwordHash TEXT, nombres TEXT, apellidos TEXT,
                    correo TEXT, estado TEXT
                );
                CREATE TABLE Rol(idRol INTEGER PRIMARY KEY, codigo TEXT);
                CREATE TABLE UsuarioRol(idUsuario INTEGER, idRol INTEGER);
                CREATE TABLE Permiso(idPermiso INTEGER PRIMARY KEY, codigo TEXT, estado TEXT);
                CREATE TABLE RolPermiso(idRol INTEGER, idPermiso INTEGER);
            ''')
            con.execute(
                "INSERT INTO Usuario VALUES (1, 'admin', ?, 'Edwin', 'Prueba', '', 'ACTIVO')",
                (password_hash,),
            )
            con.execute("INSERT INTO Rol VALUES (1, 'ADMINISTRADOR')")
            con.execute("INSERT INTO UsuarioRol VALUES (1, 1)")
            con.execute("INSERT INTO Permiso VALUES (1, 'SISTEMA.ADMIN', 'ACTIVO')")
            con.execute("INSERT INTO RolPermiso VALUES (1, 1)")

    def test_importacion_lote_es_atomica_e_idempotente(self):
        payload = {
            "operation_id": "STAGE9-IMPORT-0001",
            "import_type": "COLABORADORES",
            "update_existing": False,
            "total_rows": 1,
            "rows": [{
                "numero_fila": 2,
                "accion": "NUEVO",
                "valido": True,
                "datos": {
                    "dni": "12345678",
                    "nombres": "Ana",
                    "apellido_paterno": "Pérez",
                    "apellido_materno": "López",
                    "fecha_nacimiento": "1990-01-01",
                    "correo": "ana@example.com",
                    "telefono": "999111222",
                    "fecha_ingreso_mainin": "2026-01-01",
                    "estado": "ACTIVO",
                },
            }],
        }
        first = self.client.post("/api/v1/imports/batch", headers=self.headers, json=payload)
        self.assertEqual(first.status_code, 201, first.text)
        self.assertEqual(first.json()["inserted"], 1)
        self.assertFalse(first.json()["replayed"])

        second = self.client.post("/api/v1/imports/batch", headers=self.headers, json=payload)
        self.assertEqual(second.status_code, 201, second.text)
        self.assertTrue(second.json()["replayed"])

        collaborators = self.client.get(
            "/api/v1/collaborators?include_inactive=true",
            headers=self.headers,
        )
        self.assertEqual(collaborators.status_code, 200)
        self.assertEqual(len(collaborators.json()), 1)

    def test_importacion_lote_revierte_todo_si_una_fila_falla(self):
        payload = {
            "operation_id": "STAGE9-IMPORT-ROLLBACK-0001",
            "import_type": "COLABORADORES",
            "update_existing": False,
            "total_rows": 2,
            "rows": [
                {
                    "numero_fila": 2,
                    "accion": "NUEVO",
                    "valido": True,
                    "datos": {
                        "dni": "87654321",
                        "nombres": "Luis",
                        "apellido_paterno": "Prueba",
                        "apellido_materno": "Uno",
                        "estado": "ACTIVO",
                    },
                },
                {
                    "numero_fila": 3,
                    "accion": "NUEVO",
                    "valido": True,
                    "datos": {
                        "dni": "123",
                        "nombres": "Luis",
                        "apellido_paterno": "Inválido",
                        "apellido_materno": "Dos",
                        "estado": "ACTIVO",
                    },
                },
            ],
        }
        response = self.client.post(
            "/api/v1/imports/batch", headers=self.headers, json=payload
        )
        self.assertEqual(response.status_code, 422, response.text)

        collaborators = self.client.get(
            "/api/v1/collaborators?include_inactive=true",
            headers=self.headers,
        )
        self.assertEqual(collaborators.status_code, 200)
        self.assertEqual(
            [row for row in collaborators.json() if row.get("dni") == "87654321"],
            [],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
