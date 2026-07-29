from __future__ import annotations

import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from config.version import CENTRAL_ARCHITECTURE_VERSION, DISPLAY_VERSION, VERSION
from server.remote_security import LoginRateLimiter

try:
    from fastapi.testclient import TestClient
    SERVER_DEPS = True
except ImportError:
    SERVER_DEPS = False


class ArquitecturaCentralEtapa11SourceTests(unittest.TestCase):
    def test_version_etapa11(self):
        self.assertEqual(VERSION, "4.0.0")
        self.assertEqual(DISPLAY_VERSION, "Desktop 4.0 · Alineado con Web/PWA 5.0")
        self.assertEqual(CENTRAL_ARCHITECTURE_VERSION, "3.0-alpha11")

    def test_fuentes_contienen_tunel_y_proteccion(self):
        root = Path(__file__).resolve().parents[1]
        remote = (root / "services" / "remote_access_manager.py").read_text(encoding="utf-8")
        view = (root / "views" / "conexion_central.py").read_text(encoding="utf-8")
        app = (root / "server" / "app.py").read_text(encoding="utf-8")
        self.assertIn("trycloudflare", remote)
        self.assertIn("MAININ_REQUIRE_APPROVED_DEVICES=true", remote)
        self.assertIn('self.tabs.add("Acceso remoto")', view)
        self.assertIn("LoginRateLimiter", app)
        self.assertIn("x-forwarded-proto", app)

    def test_scripts_remotos_disponibles(self):
        root = Path(__file__).resolve().parents[1]
        expected = [
            "instalar_cloudflared_macos.sh",
            "iniciar_tunel_prueba_macos.sh",
            "detener_tunel_prueba_macos.sh",
            "verificar_acceso_remoto_macos.sh",
            "instalar_inicio_automatico_api_macos.sh",
            "actualizar_etapa11_acceso_remoto_macos.sh",
        ]
        for name in expected:
            self.assertTrue((root / "scripts" / name).is_file(), name)

    def test_limitador_bloquea_y_limpia(self):
        limiter = LoginRateLimiter(attempts=3, window_seconds=60)
        self.assertFalse(limiter.is_blocked("1.2.3.4"))
        limiter.register_failure("1.2.3.4")
        limiter.register_failure("1.2.3.4")
        limiter.register_failure("1.2.3.4")
        self.assertTrue(limiter.is_blocked("1.2.3.4"))
        limiter.register_success("1.2.3.4")
        self.assertFalse(limiter.is_blocked("1.2.3.4"))

    def test_entorno_remoto_exige_dispositivo(self):
        from services.local_server_manager import LocalServerManager
        from services.remote_access_manager import RemoteAccessManager

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(LocalServerManager, "data_dir", return_value=root), patch(
                "services.local_server_manager.PostgreSQLLocalManager.load_env",
                return_value={"MAININ_DATABASE_URL": "postgresql+psycopg://x"},
            ):
                RemoteAccessManager._write_remote_server_environment()
                values = LocalServerManager._persistent_environment()
                self.assertEqual(values["MAININ_REMOTE_ACCESS"], "true")
                self.assertEqual(values["MAININ_REQUIRE_APPROVED_DEVICES"], "true")
                self.assertEqual(values["MAININ_ENV"], "production")


@unittest.skipUnless(SERVER_DEPS, "Dependencias de servidor no instaladas")
class ArquitecturaCentralEtapa11ServerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.legacy = self.root / "legacy.db"
        with sqlite3.connect(self.legacy) as con:
            con.execute("CREATE TABLE Usuario(idUsuario INTEGER PRIMARY KEY)")
        self.env = patch.dict(
            os.environ,
            {
                "MAININ_SERVER_DATA_DIR": str(self.root / "server"),
                "MAININ_LEGACY_SQLITE_PATH": str(self.legacy),
                "MAININ_DATABASE_URL": f"sqlite:///{(self.root / 'central.db').as_posix()}",
                "MAININ_JWT_SECRET": "r" * 64,
                "MAININ_ENV": "production",
                "MAININ_REMOTE_ACCESS": "true",
                "MAININ_REQUIRE_APPROVED_DEVICES": "true",
                "MAININ_LOGIN_RATE_LIMIT_ATTEMPTS": "3",
                "MAININ_LOGIN_RATE_LIMIT_WINDOW_SECONDS": "900",
            },
            clear=False,
        )
        self.env.start()

        from server.app import create_app
        from server.settings import ServerSettings

        self.app = create_app(ServerSettings.load(data_dir=self.root / "server"))
        self.client = TestClient(self.app)
        self.remote_headers = {
            "cf-connecting-ip": "203.0.113.25",
            "x-forwarded-for": "203.0.113.25",
            "x-forwarded-proto": "https",
        }

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def test_health_remoto_seguro(self):
        response = self.client.get("/api/v1/health", headers=self.remote_headers)
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertEqual(payload["api_version"], "3.0-alpha11")
        self.assertTrue(payload["remote_access"])
        self.assertTrue(payload["approved_devices_required"])
        self.assertEqual(payload["transport"], "https_tunnel")
        self.assertIsNone(self.app.docs_url)

    def test_rechaza_tunel_sin_https(self):
        response = self.client.get(
            "/api/v1/health",
            headers={"cf-connecting-ip": "203.0.113.25", "x-forwarded-proto": "http"},
        )
        self.assertEqual(response.status_code, 426, response.text)

    def test_limita_intentos_remotos(self):
        payload = {
            "username": "no-existe",
            "password": "incorrecta",
            "device": {
                "code": "MAININ-REMOTE-TEST",
                "name": "Laptop remota",
                "operating_system": "Windows",
                "app_version": "Desktop 3.8",
            },
        }
        for _ in range(3):
            response = self.client.post(
                "/api/v1/auth/login",
                json=payload,
                headers=self.remote_headers,
            )
            self.assertEqual(response.status_code, 401, response.text)
        blocked = self.client.post(
            "/api/v1/auth/login",
            json=payload,
            headers=self.remote_headers,
        )
        self.assertEqual(blocked.status_code, 429, blocked.text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
