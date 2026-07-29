from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch


class CorreccionDashboardCentralSourceTests(unittest.TestCase):
    def test_dashboard_esta_habilitado_en_navegacion_central(self):
        root = Path(__file__).resolve().parents[1]
        source = (root / "views" / "principal.py").read_text(encoding="utf-8")
        bloque = source.split("permitidas = {", 1)[1].split("}", 1)[0]
        self.assertIn('"dashboard"', bloque)

    def test_dashboard_usa_espejo_central_y_api_autoriza_dashboard(self):
        root = Path(__file__).resolve().parents[1]
        controller = (root / "controllers" / "dashboard.py").read_text(encoding="utf-8")
        server = (root / "server" / "app.py").read_text(encoding="utf-8")
        self.assertIn("CentralReadOnlyMirror.environment", controller)
        self.assertIn("ConnectionConfigService.load().is_central", controller)
        derived = server.split("derived_permissions = {", 1)[1].split("}", 1)[0]
        self.assertIn('"DASHBOARD.VER"', derived)


class CorreccionDashboardCentralControllerTests(unittest.TestCase):
    def test_controlador_central_construye_dashboard_dentro_del_espejo(self):
        from controllers import dashboard as module

        eventos = []

        @contextmanager
        def fake_environment(*, force=False):
            eventos.append(("enter", force))
            yield Path("/tmp/central_cache/database/dbhistorial.db")
            eventos.append(("exit", force))

        modelo = MagicMock()
        modelo.obtener_dashboard_ejecutivo.return_value = {
            "resumen": {"colaboradores": 9},
            "categorias": [],
            "top_clientes": [],
            "top_especialidades": [],
            "alertas_calidad": [],
        }

        with (
            patch.object(
                module.ConnectionConfigService,
                "load",
                return_value=SimpleNamespace(is_central=True),
            ),
            patch.object(module.CentralReadOnlyMirror, "environment", side_effect=fake_environment),
            patch.object(module, "Dashboard", return_value=modelo),
        ):
            controller = module.ControllerDashboard()
            resultado = controller.obtener_dashboard_ejecutivo()

        self.assertEqual(resultado["resumen"]["colaboradores"], 9)
        self.assertEqual(eventos, [("enter", True), ("exit", True)])
        modelo.obtener_dashboard_ejecutivo.assert_called_once_with()


if __name__ == "__main__":
    unittest.main(verbosity=2)
