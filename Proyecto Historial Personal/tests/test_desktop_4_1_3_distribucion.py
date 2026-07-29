from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO

from config.version import DISPLAY_VERSION, VERSION
from services.release_diagnostics import ReleaseDiagnostics


class Desktop413DistributionTests(unittest.TestCase):
    def test_version_identifies_distribution_cut(self):
        self.assertEqual(VERSION, "4.1.3")
        self.assertIn("Desktop 4.1.3", DISPLAY_VERSION)
        self.assertIn("macOS", DISPLAY_VERSION)
        self.assertIn("Windows", DISPLAY_VERSION)

    def test_diagnostic_uses_external_user_data_directory(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(
            os.environ,
            {"MAININ_WORKFORCE_DATA_DIR": temp},
            clear=False,
        ):
            report = ReleaseDiagnostics.run()
            self.assertEqual(report["status"], "OK")
            # macOS exposes the same temporary directory through /var and
            # /private/var. Compare canonical paths, not their textual aliases.
            self.assertEqual(
                Path(report["data_root"]).resolve(),
                Path(temp).resolve(),
            )
            self.assertTrue(
                Path(temp, "config", "conexion_central.json").is_file()
            )
            self.assertIn("MAININ-", report["checks"][-1]["detail"])

    def test_build_definitions_preserve_data_and_generate_manifests(self):
        root = Path(__file__).resolve().parents[1]
        mac = (root / "scripts" / "build_macos.sh").read_text(
            encoding="utf-8"
        )
        windows = (root / "scripts" / "build_windows.ps1").read_text(
            encoding="utf-8"
        )
        installer = (
            root / "packaging" / "instalar_windows.ps1"
        ).read_text(encoding="utf-8")
        spec = (
            root / "packaging" / "mainin_workforce_planner.spec"
        ).read_text(encoding="utf-8")
        # El pin de truststore vive en requirements.txt (es un import de
        # ejecución, no solo de empaquetado). requirements-distribution.txt lo
        # arrastra con "-r requirements.txt", así que el contrato de
        # distribución se valida sobre la unión de ambos archivos.
        distribution_requirements = "\n".join(
            (root / nombre).read_text(encoding="utf-8")
            for nombre in ("requirements-distribution.txt", "requirements.txt")
        )

        self.assertIn("generar_manifiesto_release.py", mac)
        self.assertIn("hdiutil verify", mac)
        self.assertIn("-r requirements-distribution.txt", mac)
        self.assertIn("import truststore", mac)
        self.assertIn("clean_extended_attributes", mac)
        self.assertIn('mktemp -d "${TMPDIR:-/tmp}/mainin_diagnostic.XXXXXX"', mac)
        self.assertNotIn("mainin_diagnostic.XXXXXX.json", mac)
        self.assertIn("--timestamp=none", mac)
        self.assertIn("codesign --verify --deep --strict", mac)
        self.assertIn("DIAGNOSTICO EMPAQUETADO: OK", mac)
        self.assertIn("BUILD MACOS COMPLETADO", mac)
        self.assertIn("generar_manifiesto_release.py", windows)
        self.assertIn("diagnostico-instalacion", windows)
        self.assertIn("-r requirements-distribution.txt", windows)
        self.assertIn("importlib.metadata, truststore", windows)
        self.assertIn("installation_backups", installer)
        self.assertIn('collect_all(', spec)
        self.assertIn('"truststore"', spec)
        self.assertIn('"truststore._api"', spec)
        self.assertIn('"CFBundleShortVersionString": "4.1.3"', spec)
        self.assertIn("truststore>=0.10.4,<1", distribution_requirements)

    def test_source_installer_does_not_embed_temporary_endpoint(self):
        root = Path(__file__).resolve().parents[1]
        installer = (root / "INSTALAR_WINDOWS.bat").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("ngrok-free.dev", installer)
        self.assertIn("URL HTTPS del servidor central", installer)

    def test_manifest_generator_hashes_artifacts(self):
        from scripts.generar_manifiesto_release import main

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            artifact = root / "sample.bin"
            output = root / "manifest.json"
            artifact.write_bytes(b"MAININ")
            argv = [
                "generar_manifiesto_release.py",
                "--platform",
                "test",
                "--architecture",
                "test",
                "--output",
                str(output),
                str(artifact),
            ]
            with patch("sys.argv", argv), redirect_stdout(StringIO()):
                main()
            manifest = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(manifest["version"], "4.1.3")
            self.assertEqual(manifest["artifacts"][0]["size_bytes"], 6)
            self.assertEqual(len(manifest["artifacts"][0]["sha256"]), 64)


if __name__ == "__main__":
    unittest.main(verbosity=2)
