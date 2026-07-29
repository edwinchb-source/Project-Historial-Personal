from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from services.local_server_manager import LocalServerManager
from services.remote_access_manager import RemoteAccessManager, RemoteAccessStatus


class CorreccionTunelCloudflare381Tests(unittest.TestCase):
    def test_fuentes_aumentan_espera_y_preservan_url(self):
        root = Path(__file__).resolve().parents[1]
        source = (root / "services" / "remote_access_manager.py").read_text(encoding="utf-8")
        start_script = (root / "scripts" / "iniciar_tunel_prueba_macos.sh").read_text(encoding="utf-8")
        verify_script = (root / "scripts" / "verificar_acceso_remoto_macos.sh").read_text(encoding="utf-8")
        self.assertIn("wait_seconds: int = 180", source)
        self.assertIn("return cls.status()", source)
        # Desktop 3.8.2 reemplaza el script operativo por ngrok, pero conserva
        # la corrección histórica dentro del gestor Cloudflare legado.
        self.assertIn("wait_seconds=60", start_script)
        self.assertIn("deadline = time.time() + 90", verify_script)

    def test_remote_health_usa_curl_si_urllib_falla(self):
        payload = {
            "status": "ok",
            "database_engine": "postgresql",
            "approved_devices_required": True,
        }
        completed = SimpleNamespace(
            returncode=0,
            stdout=json.dumps(payload),
            stderr="",
        )
        with patch("services.remote_access_manager.urllib.request.urlopen", side_effect=OSError("dns")), patch(
            "services.remote_access_manager.shutil.which", return_value="/usr/bin/curl"
        ), patch("services.remote_access_manager.Path.is_file", return_value=True), patch(
            "services.remote_access_manager.subprocess.run", return_value=completed
        ) as run:
            result = RemoteAccessManager._remote_health(
                "https://example.trycloudflare.com",
                timeout=5,
            )
        self.assertEqual(result["status"], "ok")
        self.assertTrue(run.called)

    def test_url_detectada_no_se_destruye_por_dns_lento(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fake_process = MagicMock()
            fake_process.pid = 9876
            fake_process.poll.return_value = None
            expected = RemoteAccessStatus(
                installed=True,
                running=True,
                pid=9876,
                mode="QUICK",
                public_url="https://slow-dns.trycloudflare.com",
                local_api_url="http://127.0.0.1:8765",
                device_approval_required=True,
                cloudflared_path="/usr/bin/cloudflared",
                state_file="state",
                log_file="log",
                server_environment_file="env",
                last_started_at="now",
                health={},
                error="dns pending",
            )
            local_status = SimpleNamespace(
                health={"status": "ok"},
                database_backend="postgresql",
            )
            with patch.object(RemoteAccessManager, "cloudflared_path", return_value=Path("/usr/bin/cloudflared")), patch.object(
                RemoteAccessManager, "data_dir", return_value=root
            ), patch.object(Path, "home", return_value=root), patch.object(
                LocalServerManager, "status", return_value=local_status
            ), patch.object(LocalServerManager, "project_root", return_value=root), patch.object(
                RemoteAccessManager, "stop_quick_tunnel"
            ) as stop, patch.object(
                RemoteAccessManager, "enable_remote_server_protection"
            ), patch.object(
                RemoteAccessManager, "_extract_public_url", return_value="https://slow-dns.trycloudflare.com"
            ), patch.object(
                RemoteAccessManager, "_remote_health", side_effect=OSError("dns pending")
            ), patch.object(
                RemoteAccessManager, "status", return_value=expected
            ), patch(
                "services.remote_access_manager.subprocess.Popen", return_value=fake_process
            ), patch(
                "services.remote_access_manager.time.time", side_effect=[0, 0, 181]
            ), patch(
                "services.remote_access_manager.time.sleep", return_value=None
            ):
                result = RemoteAccessManager.start_quick_tunnel(wait_seconds=180)
            self.assertEqual(result.public_url, "https://slow-dns.trycloudflare.com")
            # Primera llamada limpia un túnel previo; no debe haber una segunda llamada destructiva por DNS lento.
            self.assertEqual(stop.call_count, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
