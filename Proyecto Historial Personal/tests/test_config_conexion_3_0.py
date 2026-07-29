from __future__ import annotations

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from services.connection_config import ConnectionConfigService


class ConnectionConfig30Tests(unittest.TestCase):
    def test_configuracion_remota_y_dispositivo_persistente(self):
        with tempfile.TemporaryDirectory() as temporal, patch.dict(
            os.environ, {"MAININ_WORKFORCE_DATA_DIR": temporal}, clear=False
        ):
            config = ConnectionConfigService.configure_remote("api.mainin.test/", 12)
            self.assertEqual(config.mode, "REMOTE")
            self.assertEqual(config.api_url, "https://api.mainin.test")
            self.assertEqual(config.timeout_seconds, 12)
            codigo = config.device_code
            self.assertTrue(codigo.startswith("MAININ-"))
            recargada = ConnectionConfigService.load()
            self.assertEqual(recargada.device_code, codigo)
            self.assertTrue(ConnectionConfigService.config_path().exists())

    def test_regreso_a_modo_local(self):
        with tempfile.TemporaryDirectory() as temporal, patch.dict(
            os.environ, {"MAININ_WORKFORCE_DATA_DIR": temporal}, clear=False
        ):
            ConnectionConfigService.configure_remote("http://127.0.0.1:8765")
            config = ConnectionConfigService.configure_local()
            self.assertEqual(config.mode, "LOCAL")
            self.assertFalse(config.is_remote)


if __name__ == "__main__":
    unittest.main(verbosity=2)
