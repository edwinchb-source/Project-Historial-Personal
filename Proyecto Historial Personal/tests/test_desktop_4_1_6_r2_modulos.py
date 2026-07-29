from __future__ import annotations

import ast
from pathlib import Path
import unittest


class Desktop416R2CentralModulesTests(unittest.TestCase):
    MODULES = {
        "planes_guardados": ("PlanesGuardadosView", "views/planes_guardados.py"),
        "habilitaciones": ("HabilitacionesView", "views/habilitaciones.py"),
        "disponibilidad": ("DisponibilidadView", "views/disponibilidad.py"),
        "reportes_gerenciales": (
            "ReportesGerencialesView",
            "views/reportes_gerenciales.py",
        ),
    }

    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).resolve().parents[1]
        cls.principal_path = cls.root / "views" / "principal.py"
        cls.principal_source = cls.principal_path.read_text(encoding="utf-8")
        cls.principal_tree = ast.parse(cls.principal_source)

    def test_principal_imports_all_central_views(self):
        imported_names = {
            alias.name
            for node in ast.walk(self.principal_tree)
            if isinstance(node, ast.ImportFrom)
            for alias in node.names
        }
        for view_class, _path in self.MODULES.values():
            with self.subTest(view=view_class):
                self.assertIn(view_class, imported_names)

    def test_remote_allowlist_contains_all_four_modules(self):
        allowlists = [
            {
                value.value
                for value in node.value.elts
                if isinstance(value, ast.Constant)
                and isinstance(value.value, str)
            }
            for node in ast.walk(self.principal_tree)
            if isinstance(node, ast.Assign)
            and any(
                isinstance(target, ast.Name) and target.id == "permitidas"
                for target in node.targets
            )
            and isinstance(node.value, ast.Set)
        ]
        self.assertEqual(len(allowlists), 1)
        for module_key in self.MODULES:
            with self.subTest(module=module_key):
                self.assertIn(module_key, allowlists[0])

    def test_navigation_builds_all_four_views(self):
        comparisons = {
            comparator.value
            for node in ast.walk(self.principal_tree)
            if isinstance(node, ast.Compare)
            for comparator in node.comparators
            if isinstance(comparator, ast.Constant)
            and isinstance(comparator.value, str)
        }
        called_names = {
            node.func.id
            for node in ast.walk(self.principal_tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
        }
        for module_key, (view_class, _path) in self.MODULES.items():
            with self.subTest(module=module_key):
                self.assertIn(module_key, comparisons)
                self.assertIn(view_class, called_names)

    def test_modules_use_central_session_and_never_sqlite(self):
        forbidden = (
            "import sqlite3",
            "from models",
            "from config.config import DB_PATH",
            "Conexion(",
        )
        for module_key, (_view_class, relative_path) in self.MODULES.items():
            source = (self.root / relative_path).read_text(encoding="utf-8")
            with self.subTest(module=module_key):
                self.assertIn("from services.central_session import CentralSession", source)
                self.assertIn("CentralSession.client()", source)
                for token in forbidden:
                    self.assertNotIn(token, source)

    def test_api_client_exposes_required_endpoints(self):
        source = (self.root / "services" / "api_client.py").read_text(
            encoding="utf-8"
        )
        tree = ast.parse(source)
        methods = {
            node.name
            for node in ast.walk(tree)
            if isinstance(node, ast.FunctionDef)
        }
        expected = {
            "derived_snapshot",
            "list_plans",
            "get_plan",
            "list_plan_versions",
            "create_plan",
            "change_plan_status",
            "list_enablements",
            "create_enablement",
            "update_enablement",
            "list_availability",
            "create_availability",
            "update_availability",
        }
        self.assertTrue(expected.issubset(methods), expected - methods)

    def test_visible_identity_remains_workforce_planner(self):
        self.assertIn('self.title(\n            "Workforce Planner"', self.principal_source)
        self.assertIn("¿Desea cerrar Workforce Planner?", self.principal_source)
        self.assertNotIn('"MAININ Workforce Planner"', self.principal_source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
