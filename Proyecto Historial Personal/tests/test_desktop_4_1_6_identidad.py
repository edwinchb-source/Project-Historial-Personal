from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from config.version import (
    API_APP_VERSION,
    APP_DATA_FOLDER,
    APP_NAME,
    DISPLAY_VERSION,
    VERSION,
)
from services.connection_config import ConnectionConfigService
from services.release_diagnostics import ReleaseDiagnostics


class Desktop416IdentityTests(unittest.TestCase):
    def test_version_identifies_distribution_cut(self):
        self.assertEqual(APP_NAME, "Workforce Planner")
        self.assertEqual(APP_DATA_FOLDER, "MAININ Workforce Planner")
        self.assertEqual(VERSION, "4.1.6")
        self.assertIn("Desktop 4.1.6", DISPLAY_VERSION)
        self.assertIn("macOS", DISPLAY_VERSION)
        self.assertIn("Windows", DISPLAY_VERSION)

    def test_api_version_respects_server_contract(self):
        self.assertEqual(API_APP_VERSION, "Desktop 4.1.6")
        self.assertLessEqual(len(API_APP_VERSION), 40)
        self.assertGreater(len(DISPLAY_VERSION), 40)

    def test_saved_long_version_is_replaced_before_login(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(
            os.environ,
            {"MAININ_WORKFORCE_DATA_DIR": temp},
            clear=False,
        ):
            path = Path(temp, "config", "conexion_central.json")
            path.parent.mkdir(parents=True)
            path.write_text(
                json.dumps(
                    {
                        "mode": "PRUEBA_CENTRAL",
                        "api_url": "http://127.0.0.1:8765",
                        "timeout_seconds": 8,
                        "device_code": "MAININ-TEST",
                        "device_name": "Mac de prueba",
                        "operating_system": "macOS",
                        "app_version": "Desktop 4.1.5",
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            config = ConnectionConfigService.load()

            self.assertEqual(config.app_version, API_APP_VERSION)
            persisted = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(persisted["app_version"], API_APP_VERSION)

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
        version_info = (
            root / "packaging" / "version_info.txt"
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
        self.assertIn("sanitize_app_bundle", mac)
        self.assertIn("assert_no_forbidden_xattrs", mac)
        self.assertIn("/usr/bin/ditto --norsrc --noextattr", mac)
        self.assertIn("com\\.apple\\.(FinderInfo|ResourceFork)", mac)
        self.assertIn(
            'mktemp -d "${TMPDIR:-/tmp}/workforce_planner_diagnostic.XXXXXX"',
            mac,
        )
        self.assertNotIn("workforce_planner_diagnostic.XXXXXX.json", mac)
        self.assertIn("--timestamp=none", mac)
        self.assertIn("codesign --verify --deep --strict", mac)
        self.assertLess(
            mac.index('sanitize_app_bundle "$app_path" "$signing_app"'),
            mac.index("codesign --force --deep --sign -"),
        )
        self.assertLess(
            mac.index('assert_no_forbidden_xattrs "$dmg_root/$app_name.app"'),
            mac.index("hdiutil create"),
        )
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
        self.assertIn('name="Workforce Planner.app"', spec)
        self.assertIn('"CFBundleDisplayName": "Workforce Planner"', spec)
        self.assertIn('"CFBundleShortVersionString": "4.1.6"', spec)
        self.assertIn("filevers=(4, 1, 6, 0)", version_info)
        self.assertIn("prodvers=(4, 1, 6, 0)", version_info)
        self.assertIn("FileVersion', u'4.1.6'", version_info)
        self.assertIn("ProductVersion', u'4.1.6'", version_info)
        self.assertIn("ProductName', u'Workforce Planner'", version_info)
        self.assertIn("truststore>=0.10.4,<1", distribution_requirements)
        self.assertIn('data_folder="MAININ Workforce Planner"', mac)
        self.assertIn('$DataFolder = "MAININ Workforce Planner"', windows)
        self.assertIn('$DataFolder = "MAININ Workforce Planner"', installer)

    def test_desktop_surfaces_use_the_agreed_identity(self):
        root = Path(__file__).resolve().parents[1]
        principal = (root / "views" / "principal.py").read_text(encoding="utf-8")
        login = (root / "views" / "login.py").read_text(encoding="utf-8")
        topbar = (
            root / "views" / "components" / "barra_superior.py"
        ).read_text(encoding="utf-8")
        connection = (
            root / "views" / "configuracion_conexion.py"
        ).read_text(encoding="utf-8")
        runtime_paths = (
            root / "services" / "runtime_paths.py"
        ).read_text(encoding="utf-8")

        self.assertIn('"Workforce Planner"', principal)
        self.assertIn('text="Workforce Planner"', login)
        self.assertIn('text="Workforce Planner"', topbar)
        self.assertIn("Empujar · Sostener · Mantener", login)
        self.assertIn("Empujar · Sostener · Mantener", topbar)
        self.assertIn("Conexión de Workforce Planner", connection)
        self.assertNotIn("MAININ WORKFORCE PLANNER", principal + login + topbar)
        self.assertIn("from config.version import APP_DATA_FOLDER", runtime_paths)
        self.assertIn("_APP_FOLDER = APP_DATA_FOLDER", runtime_paths)

    def test_source_installer_does_not_embed_temporary_endpoint(self):
        root = Path(__file__).resolve().parents[1]
        installer = (root / "INSTALAR_WINDOWS.bat").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("ngrok-free.dev", installer)
        self.assertIn("URL HTTPS del servidor central", installer)

    def test_manifest_generator_hashes_artifacts(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            artifact = root / "sample.bin"
            output = root / "manifest.json"
            artifact.write_bytes(b"MAININ")
            project_root = Path(__file__).resolve().parents[1]
            script = (
                project_root
                / "scripts"
                / "generar_manifiesto_release.py"
            )
            environment = os.environ.copy()
            environment.pop("PYTHONPATH", None)
            result = subprocess.run(
                [
                    sys.executable,
                    str(script),
                    "--platform",
                    "test",
                    "--architecture",
                    "test",
                    "--output",
                    str(output),
                    str(artifact),
                ],
                cwd=root,
                env=environment,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(
                result.returncode,
                0,
                msg=f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}",
            )
            self.assertTrue(output.is_file())
            manifest = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(manifest["application"], "Workforce Planner")
            self.assertEqual(manifest["version"], "4.1.6")
            self.assertEqual(manifest["artifacts"][0]["size_bytes"], 6)
            self.assertEqual(len(manifest["artifacts"][0]["sha256"]), 64)

    def test_manifest_generator_bootstraps_project_root(self):
        root = Path(__file__).resolve().parents[1]
        script = (
            root / "scripts" / "generar_manifiesto_release.py"
        ).read_text(encoding="utf-8")
        self.assertIn("Path(__file__).resolve().parents[1]", script)
        self.assertIn("sys.path.insert(0, str(PROJECT_ROOT))", script)


if __name__ == "__main__":
    unittest.main(verbosity=2)
