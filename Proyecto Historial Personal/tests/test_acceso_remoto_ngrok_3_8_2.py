from __future__ import annotations

import io
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from config.version import DISPLAY_VERSION, VERSION
from services.api_client import MaininApiClient
from services.connection_config import ConnectionConfig
from services.ngrok_access_manager import NgrokAccessManager

try:
    from fastapi.testclient import TestClient
    SERVER_DEPS = True
except ImportError:
    SERVER_DEPS = False


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self):
        return json.dumps(self.payload).encode("utf-8")


class AccesoRemotoNgrok382SourceTests(unittest.TestCase):
    def test_version_desktop_382(self):
        self.assertEqual(VERSION, "4.0.0")
        self.assertEqual(DISPLAY_VERSION, "Desktop 4.0 · Alineado con Web/PWA 5.0")

    def test_fuentes_ngrok_disponibles(self):
        root = Path(__file__).resolve().parents[1]
        manager = (root / "services" / "ngrok_access_manager.py").read_text(encoding="utf-8")
        client = (root / "services" / "api_client.py").read_text(encoding="utf-8")
        view = (root / "views" / "conexion_central.py").read_text(encoding="utf-8")
        self.assertIn("NGROK_AGENT_API", manager)
        self.assertIn("ngrok-skip-browser-warning", manager)
        self.assertIn("ngrok-skip-browser-warning", client)
        self.assertIn("Instalar ngrok", view)

    def test_remote_health_agrega_header_skip_browser_warning(self):
        payload = {
            "status": "ok",
            "database_engine": "postgresql",
            "remote_provider": "ngrok",
        }
        captured = {}

        def fake_urlopen(request, timeout):
            captured["headers"] = dict(request.header_items())
            captured["timeout"] = timeout
            return FakeResponse(payload)

        with patch(
            "services.ngrok_access_manager.urllib.request.urlopen",
            side_effect=fake_urlopen,
        ):
            result = NgrokAccessManager._remote_health(
                "https://mainin-test.ngrok-free.app",
                timeout=5,
            )
        normalized = {key.lower(): value for key, value in captured["headers"].items()}
        self.assertEqual(normalized["ngrok-skip-browser-warning"], "1")
        self.assertEqual(result["status"], "ok")

    def test_cliente_agrega_header_ngrok(self):
        config = ConnectionConfig(
            mode="REMOTE",
            api_url="https://mainin-test.ngrok-free.app",
            timeout_seconds=8,
            device_code="MAININ-TEST",
            device_name="Laptop",
            operating_system="Windows",
            app_version="Desktop 4.0",
        )
        client = MaininApiClient(config)
        captured = {}

        def fake_urlopen(request, timeout, context=None):
            captured["headers"] = dict(request.header_items())
            captured["context"] = context
            return FakeResponse({"status": "ok"})

        with patch("services.api_client.urllib.request.urlopen", side_effect=fake_urlopen):
            result = client.health()
        normalized = {key.lower(): value for key, value in captured["headers"].items()}
        self.assertEqual(normalized["ngrok-skip-browser-warning"], "1")
        self.assertIs(captured["context"], client.ssl_context)
        self.assertEqual(result["status"], "ok")

    def test_agent_api_detecta_url_https(self):
        payload = {
            "tunnels": [
                {
                    "public_url": "https://mainin-test.ngrok-free.app",
                    "proto": "https",
                }
            ]
        }
        with patch(
            "services.ngrok_access_manager.urllib.request.urlopen",
            return_value=FakeResponse(payload),
        ):
            url = NgrokAccessManager._url_from_agent_api(timeout=1)
        self.assertEqual(url, "https://mainin-test.ngrok-free.app")


@unittest.skipUnless(SERVER_DEPS, "Dependencias de servidor no instaladas")
class AccesoRemotoNgrok382ServerTests(unittest.TestCase):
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
                "MAININ_JWT_SECRET": "n" * 64,
                "MAININ_ENV": "production",
                "MAININ_REMOTE_ACCESS": "true",
                "MAININ_REMOTE_PROVIDER": "ngrok",
                "MAININ_REQUIRE_APPROVED_DEVICES": "true",
            },
            clear=False,
        )
        self.env.start()

        from server.app import create_app
        from server.settings import ServerSettings

        self.app = create_app(ServerSettings.load(data_dir=self.root / "server"))
        self.client = TestClient(self.app)
        self.ngrok_headers = {
            "x-forwarded-for": "203.0.113.25",
            "x-forwarded-proto": "https",
            "x-forwarded-host": "mainin-test.ngrok-free.app",
            "host": "mainin-test.ngrok-free.app",
        }

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def test_health_ngrok_seguro(self):
        response = self.client.get("/api/v1/health", headers=self.ngrok_headers)
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertEqual(payload["remote_provider"], "ngrok")
        self.assertEqual(payload["transport"], "https_tunnel")
        self.assertTrue(payload["approved_devices_required"])

    def test_rechaza_ngrok_sin_https(self):
        headers = dict(self.ngrok_headers)
        headers["x-forwarded-proto"] = "http"
        response = self.client.get("/api/v1/health", headers=headers)
        self.assertEqual(response.status_code, 426, response.text)

    def test_rechaza_cloudflare_si_servidor_espera_ngrok(self):
        response = self.client.get(
            "/api/v1/health",
            headers={
                "cf-connecting-ip": "203.0.113.25",
                "x-forwarded-for": "203.0.113.25",
                "x-forwarded-proto": "https",
                "host": "api.example.com",
            },
        )
        self.assertEqual(response.status_code, 403, response.text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
