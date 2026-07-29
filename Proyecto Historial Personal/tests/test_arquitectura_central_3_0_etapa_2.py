from __future__ import annotations

import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

try:
    from fastapi.testclient import TestClient
    from sqlalchemy import select
    DEPENDENCIAS = True
except ImportError:
    DEPENDENCIAS = False

from services.password_service import PasswordService


@unittest.skipUnless(DEPENDENCIAS, "Dependencias de servidor no instaladas")
class ArquitecturaCentralEtapa2Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.legacy = self.root / "legacy.db"
        self.central = self.root / "central.db"
        self._crear_legacy()
        self.env = patch.dict(
            os.environ,
            {
                "MAININ_SERVER_DATA_DIR": str(self.root / "server"),
                "MAININ_LEGACY_SQLITE_PATH": str(self.legacy),
                "MAININ_DATABASE_URL": f"sqlite:///{self.central.as_posix()}",
                "MAININ_JWT_SECRET": "y" * 64,
                "MAININ_REQUIRE_APPROVED_DEVICES": "false",
            },
            clear=False,
        )
        self.env.start()

        from server.settings import ServerSettings
        from server.database import CentralDatabase
        from server.migration import LegacySQLiteMigrator

        self.settings = ServerSettings.load(data_dir=self.root / "server")
        self.database = CentralDatabase(self.settings)
        self.database.initialize()
        self.migrator = LegacySQLiteMigrator(self.database, self.legacy)

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def _crear_legacy(self):
        password_hash = PasswordService.generar_hash("ClaveSegura123")
        with sqlite3.connect(self.legacy) as con:
            con.executescript(
                """
                CREATE TABLE Rol(idRol INTEGER PRIMARY KEY, codigo TEXT, nombre TEXT, descripcion TEXT, estado TEXT);
                CREATE TABLE Permiso(idPermiso INTEGER PRIMARY KEY, codigo TEXT, nombre TEXT, modulo TEXT, estado TEXT);
                CREATE TABLE Usuario(
                    idUsuario INTEGER PRIMARY KEY, usuario TEXT UNIQUE, passwordHash TEXT,
                    nombres TEXT, apellidos TEXT, correo TEXT, estado TEXT,
                    debeCambiarClave INTEGER, intentosFallidos INTEGER,
                    bloqueadoHasta TEXT, fechaCreacion TEXT, ultimoAcceso TEXT
                );
                CREATE TABLE UsuarioRol(idUsuario INTEGER, idRol INTEGER);
                CREATE TABLE RolPermiso(idRol INTEGER, idPermiso INTEGER);
                CREATE TABLE Cliente(
                    idCliente INTEGER PRIMARY KEY, codigo TEXT, nombre TEXT,
                    razonSocial TEXT, ruc TEXT, estado TEXT, fechaCreacion TEXT
                );
                CREATE TABLE UnidadMinera(
                    idUnidad INTEGER PRIMARY KEY, idCliente INTEGER, codigo TEXT, nombre TEXT,
                    departamento TEXT, provincia TEXT, distrito TEXT, estado TEXT
                );
                CREATE TABLE Contrato(
                    idContrato INTEGER PRIMARY KEY, idCliente INTEGER, codigo TEXT, nombre TEXT,
                    tipoContrato TEXT, fechaInicio TEXT, fechaFin TEXT, estado TEXT
                );
                CREATE TABLE Especialidad(
                    idEspecialidad INTEGER PRIMARY KEY, codigo TEXT, nombre TEXT,
                    descripcion TEXT, estado TEXT, fechaCreacion TEXT
                );
                CREATE TABLE Cargo(
                    idCargo INTEGER PRIMARY KEY, idEspecialidad INTEGER, codigo TEXT, nombre TEXT,
                    categoria TEXT, descripcion TEXT, estado TEXT, fechaCreacion TEXT
                );
                """
            )
            con.execute("INSERT INTO Rol VALUES (1, 'ADMINISTRADOR', 'Administrador', '', 'ACTIVO')")
            permissions = [
                (1, "SISTEMA.ADMIN", "Administración", "sistema", "ACTIVO"),
                (2, "CLIENTES.VER", "Clientes", "clientes", "ACTIVO"),
                (3, "UNIDADES.VER", "Unidades", "unidades", "ACTIVO"),
                (4, "CONTRATOS.VER", "Contratos", "contratos", "ACTIVO"),
                (5, "ESPECIALIDADES.VER", "Especialidades", "especialidades", "ACTIVO"),
                (6, "CARGOS.VER", "Cargos", "cargos", "ACTIVO"),
            ]
            con.executemany("INSERT INTO Permiso VALUES (?, ?, ?, ?, ?)", permissions)
            con.execute(
                "INSERT INTO Usuario VALUES (1, 'admin', ?, 'Edwin', 'Prueba', '', 'ACTIVO', 0, 0, '', '2026-07-24', '')",
                (password_hash,),
            )
            con.execute("INSERT INTO UsuarioRol VALUES (1, 1)")
            con.executemany("INSERT INTO RolPermiso VALUES (1, ?)", [(x,) for x in range(1, 7)])
            con.execute("INSERT INTO Cliente VALUES (1, 'MCP', 'Chinalco', 'Minera Chinalco Perú', '20100123456', 'ACTIVO', '2026-01-01')")
            con.execute("INSERT INTO UnidadMinera VALUES (1, 1, 'TOR', 'Toromocho', 'Junín', 'Yauli', 'Morococha', 'ACTIVO')")
            con.execute("INSERT INTO Contrato VALUES (1, 1, 'CTR-001', 'Mantenimiento', 'Servicio', '2026-01-01', '2026-12-31', 'ACTIVO')")
            con.execute("INSERT INTO Especialidad VALUES (1, 'MEC', 'Mecánica', '', 'ACTIVO', '2026-01-01')")
            con.execute("INSERT INTO Cargo VALUES (1, 1, 'MEC-T1', 'Técnico Mecánico', 'T1', '', 'ACTIVO', '2026-01-01')")

    def _client(self):
        from server.app import create_app
        return TestClient(create_app(self.settings))

    def _login(self, client):
        response = client.post(
            "/api/v1/auth/login",
            json={
                "username": "admin",
                "password": "ClaveSegura123",
                "device": {
                    "code": "MAININ-ETAPA2-DEVICE-001",
                    "name": "Equipo prueba",
                    "operating_system": "Windows",
                    "app_version": "Desktop 2.9",
                },
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()["access_token"]

    def test_dry_run_no_escribe(self):
        summary = self.migrator.migrate(dry_run=True)
        self.assertTrue(summary.dry_run)
        self.assertEqual(summary.tables["Cliente"]["read"], 1)
        from server.models import CentralClient
        with self.database.session() as db:
            self.assertEqual(len(db.scalars(select(CentralClient)).all()), 0)

    def test_migracion_idempotente_y_autenticacion_central(self):
        first = self.migrator.migrate()
        second = self.migrator.migrate()
        self.assertEqual(first.tables["Cliente"]["written"], 1)
        self.assertEqual(second.tables["Cliente"]["written"], 1)

        from server.models import CentralClient, CentralUser
        with self.database.session() as db:
            self.assertEqual(len(db.scalars(select(CentralClient)).all()), 1)
            self.assertEqual(len(db.scalars(select(CentralUser)).all()), 1)

        # Se elimina el origen para probar que el login ya usa la seguridad central.
        self.legacy.unlink()
        client = self._client()
        token = self._login(client)
        health = client.get("/api/v1/health").json()
        self.assertEqual(health["authentication"], "central")
        self.assertEqual(health["central_users"], 1)
        self.assertTrue(token)

    def test_endpoints_catalogos(self):
        self.migrator.migrate()
        client = self._client()
        token = self._login(client)
        headers = {"Authorization": f"Bearer {token}"}

        clients = client.get("/api/v1/catalogs/clientes", headers=headers)
        self.assertEqual(clients.status_code, 200, clients.text)
        self.assertEqual(clients.json()[0]["code"], "MCP")

        created = client.post(
            "/api/v1/catalogs/clientes",
            headers=headers,
            json={
                "code": "AAQ",
                "name": "Quellaveco",
                "legal_name": "Anglo American Quellaveco",
                "tax_id": "20987654321",
                "status": "ACTIVO",
            },
        )
        self.assertEqual(created.status_code, 201, created.text)
        record_id = created.json()["id_client"]

        updated = client.patch(
            f"/api/v1/catalogs/clientes/{record_id}",
            headers=headers,
            json={
                "code": "AAQ",
                "name": "Quellaveco",
                "legal_name": "Anglo American Quellaveco S.A.",
                "tax_id": "20987654321",
                "status": "ACTIVO",
            },
        )
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertIn("S.A.", updated.json()["legal_name"])

        roles = client.get("/api/v1/security/roles", headers=headers)
        users = client.get("/api/v1/security/users", headers=headers)
        self.assertEqual(roles.status_code, 200)
        self.assertEqual(users.status_code, 200)
        self.assertEqual(users.json()[0]["username"], "admin")


if __name__ == "__main__":
    unittest.main(verbosity=2)
