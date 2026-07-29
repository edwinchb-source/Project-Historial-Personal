from __future__ import annotations

import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from services.password_service import PasswordService

try:
    from fastapi.testclient import TestClient
    SERVER_DEPS = True
except ImportError:
    SERVER_DEPS = False


class CorreccionPermisosConsultaSourceTests(unittest.TestCase):
    def test_fuente_incorpora_lectura_derivada_sin_cambiar_menu(self):
        root = Path(__file__).resolve().parents[1]
        app_source = (root / "server" / "app.py").read_text(encoding="utf-8")
        menu_source = (root / "views" / "components" / "menu_lateral.py").read_text(encoding="utf-8")
        self.assertIn("DERIVED_DATA_READ_PERMISSIONS", app_source)
        self.assertIn('require_data_read("CLIENTES.VER")', app_source)
        self.assertIn('("Clientes", "clientes", "CLIENTES.VER")', menu_source)


@unittest.skipUnless(SERVER_DEPS, "Dependencias de servidor no instaladas")
class CorreccionPermisosConsultaServerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.legacy = self.root / "legacy.db"
        with sqlite3.connect(self.legacy) as con:
            con.execute("CREATE TABLE Usuario(idUsuario INTEGER PRIMARY KEY)")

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
        from server.models import (
            CentralClient,
            CentralPermission,
            CentralRole,
            CentralRolePermission,
            CentralUser,
            CentralUserRole,
        )

        app = create_app(ServerSettings.load(data_dir=self.root / "server"))
        self.client = TestClient(app)
        central_db = app.state.central_db
        with central_db.session() as db:
            role = CentralRole(code="CONSULTA", name="Consulta", status="ACTIVO")
            permission = CentralPermission(
                code="CONSULTAS.VER",
                name="Consultas",
                module="consultas",
                status="ACTIVO",
            )
            db.add_all([role, permission])
            db.flush()
            user = CentralUser(
                username="consulta10",
                password_hash=PasswordService.generar_hash("ClaveConsulta123"),
                first_names="Usuario",
                last_names="Consulta",
                email="",
                status="ACTIVO",
            )
            db.add(user)
            db.flush()
            db.add(CentralUserRole(id_user=user.id_user, id_role=role.id_role))
            db.add(CentralRolePermission(id_role=role.id_role, id_permission=permission.id_permission))
            db.add(CentralClient(
                code="MCP",
                name="Minera Chinalco",
                legal_name="Minera Chinalco Perú S.A.",
                tax_id="20506675457",
                status="ACTIVO",
            ))

        login = self.client.post("/api/v1/auth/login", json={
            "username": "consulta10",
            "password": "ClaveConsulta123",
            "device": {
                "code": "MAININ-CONSULTA-TEST",
                "name": "Consulta Test",
                "operating_system": "macOS",
                "app_version": "Desktop 3.7",
            },
        })
        self.assertEqual(login.status_code, 200, login.text)
        self.headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def test_consultas_puede_leer_clientes_sin_recibir_clientes_ver(self):
        me = self.client.get("/api/v1/auth/me", headers=self.headers)
        self.assertEqual(me.status_code, 200, me.text)
        permissions = set(me.json().get("permissions") or me.json().get("permisos") or [])
        self.assertIn("CONSULTAS.VER", permissions)
        self.assertNotIn("CLIENTES.VER", permissions)

        response = self.client.get("/api/v1/catalogs/clientes", headers=self.headers)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(len(response.json()), 1)

    def test_consultas_no_puede_escribir_clientes(self):
        response = self.client.post(
            "/api/v1/catalogs/clientes",
            headers={**self.headers, "x-mainin-write-mode": "REMOTE"},
            json={
                "code": "TEST",
                "name": "Cliente Test",
                "legal_name": "Cliente Test S.A.",
                "tax_id": "20123456789",
                "status": "ACTIVO",
            },
        )
        self.assertEqual(response.status_code, 403, response.text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
