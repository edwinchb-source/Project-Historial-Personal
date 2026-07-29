from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from config.version import CENTRAL_ARCHITECTURE_VERSION, DISPLAY_VERSION, VERSION
from services.connection_config import ConnectionConfigService
from services.local_server_manager import LOCAL_API_URL, LocalServerManager
from services.password_service import PasswordService

try:
    from fastapi.testclient import TestClient
    SERVER_DEPS = True
except ImportError:
    SERVER_DEPS = False


class ArquitecturaCentralEtapa5Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.data = self.root / "desktop"
        self.server = self.root / "server"
        self.env = patch.dict(
            os.environ,
            {
                "MAININ_WORKFORCE_DATA_DIR": str(self.data),
                "MAININ_SERVER_DATA_DIR": str(self.server),
                "MAININ_DATABASE_URL": f"sqlite:///{(self.server / 'mainin_server.db').as_posix()}",
                "MAININ_JWT_SECRET": "z" * 64,
                "MAININ_REQUIRE_APPROVED_DEVICES": "false",
            },
            clear=False,
        )
        self.env.start()
        (self.data / "database").mkdir(parents=True, exist_ok=True)
        self.legacy = self.data / "database" / "dbhistorial.db"
        self._create_legacy(self.legacy)
        os.environ["MAININ_LEGACY_SQLITE_PATH"] = str(self.legacy)

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    @staticmethod
    def _create_legacy(path: Path):
        password_hash = PasswordService.generar_hash("ClaveSegura123")
        with sqlite3.connect(path) as con:
            con.executescript(
                """
                PRAGMA foreign_keys=OFF;
                CREATE TABLE Usuario(
                    idUsuario INTEGER PRIMARY KEY, usuario TEXT UNIQUE, passwordHash TEXT,
                    nombres TEXT, apellidos TEXT, correo TEXT, estado TEXT,
                    debeCambiarClave INTEGER DEFAULT 0, intentosFallidos INTEGER DEFAULT 0,
                    bloqueadoHasta TEXT, fechaCreacion TEXT, ultimoAcceso TEXT
                );
                CREATE TABLE Rol(idRol INTEGER PRIMARY KEY, codigo TEXT, nombre TEXT, descripcion TEXT, estado TEXT);
                CREATE TABLE Permiso(idPermiso INTEGER PRIMARY KEY, codigo TEXT, nombre TEXT, modulo TEXT, estado TEXT);
                CREATE TABLE UsuarioRol(idUsuario INTEGER, idRol INTEGER);
                CREATE TABLE RolPermiso(idRol INTEGER, idPermiso INTEGER);
                CREATE TABLE Cliente(idCliente INTEGER PRIMARY KEY, codigo TEXT, nombre TEXT, razonSocial TEXT, ruc TEXT, estado TEXT, fechaCreacion TEXT);
                """
            )
            con.execute(
                "INSERT INTO Usuario VALUES (1,'admin',?,'Edwin','Prueba','','ACTIVO',0,0,'','2026-01-01','')",
                (password_hash,),
            )
            con.execute("INSERT INTO Rol VALUES (1,'ADMINISTRADOR','Administrador','','ACTIVO')")
            con.execute("INSERT INTO Permiso VALUES (1,'SISTEMA.ADMIN','Administrar','SISTEMA','ACTIVO')")
            con.execute("INSERT INTO UsuarioRol VALUES (1,1)")
            con.execute("INSERT INTO RolPermiso VALUES (1,1)")
            con.execute("INSERT INTO Cliente VALUES (1,'MCP','Chinalco','Minera Chinalco Perú','20100123456','ACTIVO','2026-01-01')")

    def test_version_stage5(self):
        self.assertEqual(VERSION, "4.0.0")
        self.assertEqual(DISPLAY_VERSION, "Desktop 4.0 · Alineado con Web/PWA 5.0")
        self.assertEqual(CENTRAL_ARCHITECTURE_VERSION, "3.0-alpha11")

    def test_settings_prioritizes_runtime_database(self):
        from server.settings import ServerSettings

        settings = ServerSettings.load(data_dir=self.server)
        self.assertEqual(settings.legacy_sqlite_path, self.legacy.resolve())

    def test_mode_switch_for_local_validation(self):
        LocalServerManager.activate_test_mode()
        config = ConnectionConfigService.load()
        self.assertTrue(config.is_test)
        self.assertEqual(config.api_url, LOCAL_API_URL)
        LocalServerManager.activate_local_mode()
        self.assertTrue(ConnectionConfigService.load().is_local)

    def test_status_is_safe_when_server_is_offline(self):
        with patch.object(LocalServerManager, "health", side_effect=OSError("offline")), patch.object(
            LocalServerManager, "server_python", return_value=self.root / "missing-python"
        ):
            status = LocalServerManager.status()
        self.assertFalse(status.running)
        self.assertFalse(status.installed)
        self.assertIn("offline", status.error)

    @unittest.skipUnless(SERVER_DEPS, "Dependencias de servidor no instaladas")
    def test_prepare_script_copies_without_modifying_source(self):
        before = self.legacy.read_bytes()
        script = Path(__file__).resolve().parents[1] / "scripts" / "preparar_base_central_prueba.py"
        result = subprocess.run(
            [sys.executable, str(script), "--source", str(self.legacy), "--reset"],
            cwd=str(script.parents[1]),
            env=os.environ.copy(),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["status"], "ok")
        self.assertTrue(payload["source_unchanged"])
        self.assertEqual(before, self.legacy.read_bytes())
        target = Path(payload["target"])
        self.assertTrue(target.exists())
        with sqlite3.connect(target) as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM central_client").fetchone()[0], 1)
            self.assertEqual(con.execute("SELECT COUNT(*) FROM central_user").fetchone()[0], 1)

    @unittest.skipUnless(SERVER_DEPS, "Dependencias de servidor no instaladas")
    def test_api_reads_migrated_local_test_database(self):
        from server.database import CentralDatabase
        from server.migration import LegacySQLiteMigrator
        from server.settings import ServerSettings
        from server.app import create_app

        settings = ServerSettings.load(data_dir=self.server)
        db = CentralDatabase(settings)
        LegacySQLiteMigrator(db, self.legacy).migrate(dry_run=False)
        with TestClient(create_app(settings)) as client:
            health = client.get("/api/v1/health")
            self.assertEqual(health.status_code, 200)
            data = health.json()
            self.assertEqual(data["status"], "ok")
            self.assertEqual(data["api_version"], "3.0-alpha11")
            self.assertEqual(data["central_users"], 1)
            self.assertEqual(data["central_clients"], 1)

    @unittest.skipUnless(SERVER_DEPS, "Dependencias de servidor no instaladas")
    def test_migration_skips_malformed_foreign_key_instead_of_aborting(self):
        with sqlite3.connect(self.legacy) as con:
            con.execute(
                "CREATE TABLE UnidadMinera(idUnidad INTEGER PRIMARY KEY, idCliente TEXT, codigo TEXT, nombre TEXT, departamento TEXT, provincia TEXT, distrito TEXT, estado TEXT)"
            )
            con.execute(
                "INSERT INTO UnidadMinera VALUES (99, '', 'SIN', 'Unidad inválida', '', '', '', 'ACTIVO')"
            )

        from server.database import CentralDatabase
        from server.migration import LegacySQLiteMigrator
        from server.settings import ServerSettings

        settings = ServerSettings.load(data_dir=self.server)
        summary = LegacySQLiteMigrator(CentralDatabase(settings), self.legacy).migrate(dry_run=False)
        self.assertEqual(summary.tables["UnidadMinera"]["skipped"], 1)
        self.assertTrue(any("dato inválido" in warning for warning in summary.warnings))


if __name__ == "__main__":
    unittest.main(verbosity=2)
