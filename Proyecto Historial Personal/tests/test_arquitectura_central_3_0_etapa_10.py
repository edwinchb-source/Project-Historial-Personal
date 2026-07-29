from __future__ import annotations

import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from config.version import CENTRAL_ARCHITECTURE_VERSION, DISPLAY_VERSION, VERSION
from services.password_service import PasswordService

try:
    from fastapi.testclient import TestClient
    from sqlalchemy import select
    SERVER_DEPS = True
except ImportError:
    SERVER_DEPS = False


class ArquitecturaCentralEtapa10SourceTests(unittest.TestCase):
    def test_version_etapa10(self):
        self.assertEqual(VERSION, "4.0.0")
        self.assertEqual(DISPLAY_VERSION, "Desktop 4.0 · Alineado con Web/PWA 5.0")
        self.assertEqual(CENTRAL_ARCHITECTURE_VERSION, "3.0-alpha11")

    def test_fuentes_contienen_control_administrativo(self):
        root = Path(__file__).resolve().parents[1]
        app = (root / "server" / "app.py").read_text(encoding="utf-8")
        view = (root / "views" / "administracion.py").read_text(encoding="utf-8")
        self.assertIn('/api/v1/security/sessions', app)
        self.assertIn('/api/v1/security/permissions', app)
        self.assertIn('revoke-sessions', app)
        self.assertIn('Roles y permisos', view)
        self.assertIn('Dispositivos', view)
        self.assertIn('Sesiones', view)


@unittest.skipUnless(SERVER_DEPS, "Dependencias de servidor no instaladas")
class ArquitecturaCentralEtapa10ServerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.legacy = self.root / "legacy.db"
        self._create_legacy()
        self.env = patch.dict(os.environ, {
            "MAININ_SERVER_DATA_DIR": str(self.root / "server"),
            "MAININ_LEGACY_SQLITE_PATH": str(self.legacy),
            "MAININ_DATABASE_URL": f"sqlite:///{(self.root / 'central.db').as_posix()}",
            "MAININ_JWT_SECRET": "y" * 64,
            "MAININ_REQUIRE_APPROVED_DEVICES": "false",
        }, clear=False)
        self.env.start()

        from server.settings import ServerSettings
        from server.app import create_app
        from server.models import (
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
            admin_role = CentralRole(code="ADMINISTRADOR", name="Administrador", status="ACTIVO")
            consulta_role = CentralRole(code="CONSULTA", name="Consulta", status="ACTIVO")
            operaciones_role = CentralRole(code="OPERACIONES", name="Operaciones", status="ACTIVO")
            permission_admin = CentralPermission(
                code="SISTEMA.ADMIN",
                name="Administrar sistema",
                module="SISTEMA",
                status="ACTIVO",
            )
            permission_view = CentralPermission(
                code="COLABORADORES.VER",
                name="Ver colaboradores",
                module="COLABORADORES",
                status="ACTIVO",
            )
            db.add_all([admin_role, consulta_role, operaciones_role, permission_admin, permission_view])
            db.flush()
            admin = CentralUser(
                username="admin",
                password_hash=PasswordService.generar_hash("ClaveSegura123"),
                first_names="Edwin",
                last_names="Administrador",
                email="",
                status="ACTIVO",
            )
            db.add(admin)
            db.flush()
            db.add(CentralUserRole(id_user=admin.id_user, id_role=admin_role.id_role))
            db.add(CentralRolePermission(id_role=admin_role.id_role, id_permission=permission_admin.id_permission))
            db.add(CentralRolePermission(id_role=admin_role.id_role, id_permission=permission_view.id_permission))
            self.admin_id = admin.id_user
            self.consulta_role_id = consulta_role.id_role
            self.operaciones_role_id = operaciones_role.id_role

        login = self._login("MAININ-STAGE10-ADMIN")
        self.assertEqual(login.status_code, 200, login.text)
        self.headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def _create_legacy(self):
        with sqlite3.connect(self.legacy) as con:
            con.execute("CREATE TABLE Usuario(idUsuario INTEGER PRIMARY KEY)")

    def _login(self, device_code: str):
        return self.client.post("/api/v1/auth/login", json={
            "username": "admin",
            "password": "ClaveSegura123",
            "device": {
                "code": device_code,
                "name": device_code,
                "operating_system": "macOS",
                "app_version": "Desktop 3.7",
            },
        })

    def test_crear_editar_y_restablecer_usuario_central(self):
        created = self.client.post(
            "/api/v1/security/users",
            headers=self.headers,
            json={
                "username": "operador01",
                "password": "ClaveOperador123",
                "first_names": "Ana",
                "last_names": "Operadora",
                "email": "ana@example.com",
                "role_code": "CONSULTA",
            },
        )
        self.assertEqual(created.status_code, 201, created.text)
        user_id = created.json()["id_user"]

        updated = self.client.patch(
            f"/api/v1/security/users/{user_id}",
            headers=self.headers,
            json={
                "first_names": "Ana María",
                "last_names": "Operadora",
                "email": "ana@mainin.pe",
                "role_code": "OPERACIONES",
                "status": "ACTIVO",
            },
        )
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(updated.json()["role"], "OPERACIONES")

        reset = self.client.patch(
            f"/api/v1/security/users/{user_id}/password",
            headers=self.headers,
            json={"password": "NuevaClave123", "revoke_sessions": True},
        )
        self.assertEqual(reset.status_code, 200, reset.text)

    def test_no_permite_desactivar_ultimo_administrador(self):
        response = self.client.patch(
            f"/api/v1/security/users/{self.admin_id}",
            headers=self.headers,
            json={
                "first_names": "Edwin",
                "last_names": "Administrador",
                "email": "",
                "role_code": "CONSULTA",
                "status": "ACTIVO",
            },
        )
        self.assertEqual(response.status_code, 409, response.text)

    def test_actualiza_permisos_de_rol_no_administrador(self):
        response = self.client.put(
            f"/api/v1/security/roles/{self.consulta_role_id}/permissions",
            headers=self.headers,
            json={"permission_codes": ["COLABORADORES.VER"]},
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["permission_codes"], ["COLABORADORES.VER"])

        protected = self.client.put(
            "/api/v1/security/roles/1/permissions",
            headers=self.headers,
            json={"permission_codes": []},
        )
        self.assertEqual(protected.status_code, 409, protected.text)

    def test_bloquear_dispositivo_revoca_sesion_y_token(self):
        second = self._login("MAININ-STAGE10-SECOND")
        self.assertEqual(second.status_code, 200, second.text)
        second_headers = {"Authorization": f"Bearer {second.json()['access_token']}"}

        sessions = self.client.get("/api/v1/security/sessions", headers=self.headers)
        self.assertEqual(sessions.status_code, 200, sessions.text)
        second_sessions = [
            row for row in sessions.json()
            if row["device_code"] == "MAININ-STAGE10-SECOND" and row["status"] == "ACTIVA"
        ]
        self.assertEqual(len(second_sessions), 1)

        blocked = self.client.patch(
            "/api/v1/devices/MAININ-STAGE10-SECOND",
            headers=self.headers,
            json={"status": "BLOQUEADO"},
        )
        self.assertEqual(blocked.status_code, 200, blocked.text)
        self.assertEqual(blocked.json()["sessions_revoked"], 1)

        me = self.client.get("/api/v1/auth/me", headers=second_headers)
        self.assertIn(me.status_code, {401, 403})

    def test_revocar_sesion_individual_invalida_token(self):
        third = self._login("MAININ-STAGE10-THIRD")
        third_headers = {"Authorization": f"Bearer {third.json()['access_token']}"}
        sessions = self.client.get("/api/v1/security/sessions", headers=self.headers).json()
        session_id = next(
            row["id"] for row in sessions
            if row["device_code"] == "MAININ-STAGE10-THIRD" and row["status"] == "ACTIVA"
        )
        revoked = self.client.post(
            f"/api/v1/security/sessions/{session_id}/revoke",
            headers=self.headers,
            json={"reason": "Prueba automática"},
        )
        self.assertEqual(revoked.status_code, 200, revoked.text)
        me = self.client.get("/api/v1/auth/me", headers=third_headers)
        self.assertEqual(me.status_code, 401, me.text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
