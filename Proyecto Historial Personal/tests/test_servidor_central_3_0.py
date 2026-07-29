from __future__ import annotations

import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

try:
    from fastapi.testclient import TestClient
    DEPENDENCIAS = True
except ImportError:
    DEPENDENCIAS = False

from services.password_service import PasswordService


@unittest.skipUnless(DEPENDENCIAS, "Dependencias de servidor no instaladas")
class ServidorCentral30Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.legacy = self.root / "legacy.db"
        self._crear_legacy()
        self.env = patch.dict(
            os.environ,
            {
                "MAININ_SERVER_DATA_DIR": str(self.root / "server"),
                "MAININ_LEGACY_SQLITE_PATH": str(self.legacy),
                "MAININ_DATABASE_URL": f"sqlite:///{(self.root / 'central.db').as_posix()}",
                "MAININ_JWT_SECRET": "x" * 64,
                "MAININ_REQUIRE_APPROVED_DEVICES": "false",
            },
            clear=False,
        )
        self.env.start()

        from server.settings import ServerSettings
        from server.app import create_app

        settings = ServerSettings.load(data_dir=self.root / "server")
        self.client = TestClient(create_app(settings))

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def _crear_legacy(self):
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
                CREATE TABLE Permiso(idPermiso INTEGER PRIMARY KEY, codigo TEXT, estado TEXT);
                CREATE TABLE RolPermiso(idRol INTEGER, idPermiso INTEGER);
                """
            )
            con.execute(
                "INSERT INTO Usuario VALUES (1, 'admin', ?, 'Edwin', 'Prueba', '', 'ACTIVO')",
                (password_hash,),
            )
            con.execute("INSERT INTO Rol VALUES (1, 'ADMINISTRADOR')")
            con.execute("INSERT INTO UsuarioRol VALUES (1, 1)")
            con.execute("INSERT INTO Permiso VALUES (1, 'SISTEMA.ADMIN', 'ACTIVO')")
            con.execute("INSERT INTO RolPermiso VALUES (1, 1)")

    def _login(self):
        return self.client.post(
            "/api/v1/auth/login",
            json={
                "username": "admin",
                "password": "ClaveSegura123",
                "device": {
                    "code": "MAININ-TEST-DEVICE-0001",
                    "name": "Laptop de prueba",
                    "operating_system": "Windows",
                    "app_version": "Desktop 2.8",
                },
            },
        )

    def test_health(self):
        response = self.client.get("/api/v1/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["legacy_auth"], "available")
        self.assertEqual(data["central_architecture"], "3.0-alpha11")

    def test_login_me_y_dispositivo(self):
        response = self._login()
        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()
        self.assertTrue(data["access_token"])
        self.assertEqual(data["device_status"], "AUTORIZADO")

        me = self.client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {data['access_token']}"},
        )
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["usuario"], "admin")

        devices = self.client.get(
            "/api/v1/devices",
            headers={"Authorization": f"Bearer {data['access_token']}"},
        )
        self.assertEqual(devices.status_code, 200)
        self.assertEqual(len(devices.json()), 1)

    def test_credenciales_invalidas(self):
        response = self.client.post(
            "/api/v1/auth/login",
            json={
                "username": "admin",
                "password": "incorrecta",
                "device": {
                    "code": "MAININ-TEST-DEVICE-0002",
                    "name": "Laptop",
                    "operating_system": "Windows",
                    "app_version": "2.8",
                },
            },
        )
        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main(verbosity=2)
