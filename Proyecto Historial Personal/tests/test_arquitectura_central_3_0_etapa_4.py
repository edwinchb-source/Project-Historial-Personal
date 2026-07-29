from __future__ import annotations

import os
import tempfile
import unittest
from unittest.mock import Mock, patch

from controllers.cargos import ControllerCargos
from controllers.clientes import ControllerClientes
from controllers.contratos import ControllerContratos
from controllers.especialidades import ControllerEspecialidades
from controllers.unidad_minera import ControllerUnidadMinera
from services.api_client import ApiConnectionError
from services.catalogo_central_gateway import CentralModeError, CentralReadOnlyError
from services.central_session import CentralSession
from services.connection_config import ConnectionConfigService


class FakeCatalogClient:
    def __init__(self):
        self.access_token = "token-prueba"
        self.refresh_token = "refresh-prueba"
        self.created = []
        self.updated = []
        self.fail_list = False
        self.rows = {
            "clientes": [
                {
                    "id_client": 1,
                    "code": "MCP",
                    "name": "Chinalco",
                    "legal_name": "Minera Chinalco Perú",
                    "tax_id": "20100123456",
                    "status": "ACTIVO",
                    "created_at_legacy": "2026-01-01",
                }
            ],
            "unidades": [
                {
                    "id_unit": 10,
                    "id_client": 1,
                    "code": "TOR",
                    "name": "Toromocho",
                    "department": "Junín",
                    "province": "Yauli",
                    "district": "Morococha",
                    "status": "ACTIVO",
                }
            ],
            "contratos": [
                {
                    "id_contract": 20,
                    "id_client": 1,
                    "code": "MCP-001",
                    "name": "Mantenimiento Integral",
                    "contract_type": "Servicio",
                    "start_date": "2026-01-01",
                    "end_date": "2026-12-31",
                    "status": "ACTIVO",
                }
            ],
            "especialidades": [
                {
                    "id_specialty": 30,
                    "code": "MEC",
                    "name": "Mecánica",
                    "description": "Mantenimiento mecánico",
                    "status": "ACTIVO",
                    "created_at_legacy": "2026-01-01",
                }
            ],
            "cargos": [
                {
                    "id_position": 40,
                    "id_specialty": 30,
                    "code": "MEC-T1",
                    "name": "Técnico Mecánico",
                    "category": "T1",
                    "description": "Técnico mecánico T1",
                    "status": "ACTIVO",
                    "created_at_legacy": "2026-01-01",
                }
            ],
        }

    def list_catalog(self, catalog, query="", include_inactive=False):
        if self.fail_list:
            raise ApiConnectionError("API fuera de línea")
        rows = list(self.rows.get(catalog, []))
        if query:
            text = query.casefold()
            rows = [
                row
                for row in rows
                if text in str(row.get("code", "")).casefold()
                or text in str(row.get("name", "")).casefold()
            ]
        return rows

    def get_catalog(self, catalog, record_id):
        for row in self.rows.get(catalog, []):
            key = next(key for key in row if key.startswith("id_"))
            if int(row[key]) == int(record_id):
                return dict(row)
        return {}

    def create_catalog(self, catalog, payload):
        self.created.append((catalog, dict(payload)))
        return {"id_client": 2, **payload}

    def update_catalog(self, catalog, record_id, payload):
        self.updated.append((catalog, int(record_id), dict(payload)))
        return {"id_client": int(record_id), **payload}

    def logout(self):
        return {"status": "ok"}


class ArquitecturaCentralEtapa4Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = patch.dict(
            os.environ,
            {"MAININ_WORKFORCE_DATA_DIR": self.tmp.name},
            clear=False,
        )
        self.env.start()
        CentralSession.logout()

    def tearDown(self):
        CentralSession.logout()
        self.env.stop()
        self.tmp.cleanup()

    def _install(self, client):
        CentralSession.install_test_client(
            client,
            user={
                "idUsuario": 1,
                "usuario": "admin",
                "nombres": "Edwin",
                "apellidos": "Prueba",
                "rol": "ADMINISTRADOR",
                "permisos": ["SISTEMA.ADMIN", "CLIENTES.VER"],
            },
            health={"status": "ok", "api_version": "3.0-alpha4"},
        )

    def test_prueba_central_lee_api_y_bloquea_escritura(self):
        config = ConnectionConfigService.configure_test("http://127.0.0.1:8765")
        self.assertTrue(config.is_test)
        self.assertTrue(config.is_central)
        self.assertFalse(config.allows_central_writes)

        fake = FakeCatalogClient()
        self._install(fake)
        controller = ControllerClientes()
        controller.modelo.listar = Mock(side_effect=AssertionError("No debe usar SQLite"))
        rows = controller.listar()
        self.assertEqual(rows[0][1], "MCP")
        self.assertEqual(rows[0][2], "Chinalco")

        with self.assertRaises(CentralReadOnlyError):
            controller.registrar(
                "AAQ",
                "Quellaveco",
                "Anglo American Quellaveco",
                "20123456789",
            )
        self.assertEqual(fake.created, [])

    def test_remoto_escribe_solo_en_api(self):
        config = ConnectionConfigService.configure_remote("api.mainin.test", 15)
        self.assertTrue(config.is_remote)
        self.assertEqual(config.api_url, "https://api.mainin.test")

        fake = FakeCatalogClient()
        self._install(fake)
        controller = ControllerClientes()
        controller.modelo.registrar = Mock(side_effect=AssertionError("No debe escribir SQLite"))
        controller.registrar(
            "AAQ",
            "Quellaveco",
            "Anglo American Quellaveco",
            "20123456789",
        )
        self.assertEqual(len(fake.created), 1)
        self.assertEqual(fake.created[0][0], "clientes")
        self.assertEqual(fake.created[0][1]["code"], "AAQ")

    def test_falla_api_no_retorna_silenciosamente_a_sqlite(self):
        ConnectionConfigService.configure_test("http://127.0.0.1:8765")
        fake = FakeCatalogClient()
        fake.fail_list = True
        self._install(fake)
        controller = ControllerClientes()
        controller.modelo.listar = Mock(side_effect=AssertionError("No debe usar SQLite"))
        with self.assertRaises(CentralModeError) as context:
            controller.listar()
        self.assertIn("No se realizó ningún cambio en SQLite local", str(context.exception))

    def test_retorno_local_persistente(self):
        ConnectionConfigService.configure_remote("api.mainin.test")
        local = ConnectionConfigService.configure_local()
        self.assertTrue(local.is_local)
        self.assertFalse(local.is_central)
        self.assertEqual(ConnectionConfigService.load().mode, "LOCAL")

    def test_cinco_catalogos_conservan_formato_de_las_vistas(self):
        ConnectionConfigService.configure_test("http://127.0.0.1:8765")
        fake = FakeCatalogClient()
        self._install(fake)

        cliente = ControllerClientes().listar()[0]
        unidad = ControllerUnidadMinera().listar()[0]
        contrato = ControllerContratos().listar()[0]
        especialidad = ControllerEspecialidades().listar()[0]
        cargo = ControllerCargos().listar()[0]

        self.assertEqual(cliente, (1, "MCP", "Chinalco", "Minera Chinalco Perú", "20100123456", "ACTIVO", "2026-01-01"))
        self.assertEqual(unidad, (10, "MCP - Chinalco", "TOR", "Toromocho", "Junín", "Yauli", "Morococha", "ACTIVO"))
        self.assertEqual(contrato, (20, "MCP - Chinalco", "MCP-001", "Mantenimiento Integral", "Servicio", "2026-01-01", "2026-12-31", "ACTIVO"))
        self.assertEqual(especialidad, (30, "MEC", "Mecánica", "Mantenimiento mecánico", "ACTIVO", "2026-01-01"))
        self.assertEqual(cargo, (40, 30, "MEC-T1", "Técnico Mecánico", "T1", "Técnico mecánico T1", "ACTIVO", "2026-01-01"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
