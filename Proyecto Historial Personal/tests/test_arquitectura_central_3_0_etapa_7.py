from __future__ import annotations

import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from config.version import (
    API_APP_VERSION,
    CENTRAL_ARCHITECTURE_VERSION,
    DISPLAY_VERSION,
    VERSION,
)
from services.central_session import CentralSession
from services.password_service import PasswordService
from services.technical_central_gateway import TechnicalCentralGateway
from services.workforce_central_gateway import (
    CentralWorkforceReadOnlyError,
    WorkforceCentralGateway,
)

try:
    from fastapi.testclient import TestClient
    from sqlalchemy import select
    SERVER_DEPS = True
except ImportError:
    SERVER_DEPS = False


class FakeCentralClient:
    access_token = "token-prueba"

    def list_catalog(self, catalog, **_kwargs):
        if catalog == "clientes":
            return [{"id_client": 1, "name": "Chinalco"}]
        return []

    def list_projects(self, **_kwargs):
        return [{
            "id_project": 11, "id_contract": 2, "id_unit": 3,
            "id_client": 1, "code": "PR-001", "name": "Proyecto central",
            "contract": "Contrato marco", "unit": "Toromocho",
            "start_date": "2026-01-01", "end_date": "2026-02-01",
            "status": "ACTIVO",
        }]

    def get_project(self, record_id):
        return self.list_projects()[0] if int(record_id) == 11 else None

    def list_collaborators(self, **_kwargs):
        return [{
            "id_collaborator": 21, "dni": "12345678", "first_names": "Ana",
            "paternal_last_name": "Pérez", "maternal_last_name": "López",
            "birth_date": "1990-01-02", "email": "ana@mainin.pe",
            "phone": "999111222", "mainin_join_date": "2025-01-01",
            "status": "ACTIVO",
        }]

    def get_collaborator(self, record_id):
        return self.list_collaborators()[0] if int(record_id) == 21 else None

    def list_participations(self, **_kwargs):
        return [{
            "id_participation": 31, "id_collaborator": 21,
            "id_project": 11, "id_position": 4, "dni": "12345678",
            "collaborator": "Pérez López Ana", "project": "Proyecto central",
            "position": "Técnico mecánico", "start_date": "2026-01-01",
            "end_date": "2026-01-15", "days_worked": 15, "shift": "DÍA",
            "supervisor": "Supervisor Uno", "observations": "Sin observaciones",
            "performance": "18", "status": "ACTIVO",
        }]

    def get_participation(self, record_id):
        return self.list_participations()[0] if int(record_id) == 31 else None

    def list_certification_types(self, **_kwargs):
        return [{
            "id_certification_type": 41, "code": "SOL-4G", "name": "Soldadura 4G",
            "category": "SOLDADURA", "requires_expiration": True,
            "description": "Homologación", "status": "ACTIVO",
        }]

    def get_certification_type(self, record_id):
        return self.list_certification_types()[0] if int(record_id) == 41 else None

    def list_certifications(self, **_kwargs):
        return [{
            "id_collaborator_certification": 51, "id_collaborator": 21,
            "id_certification_type": 41, "dni": "12345678",
            "collaborator": "Pérez López Ana", "type_code": "SOL-4G",
            "type_name": "Soldadura 4G", "category": "SOLDADURA",
            "level": "4G", "certificate_code": "CERT-1", "issuer": "Entidad",
            "issue_date": "2026-01-01", "expiration_date": "2027-01-01",
            "observations": "", "record_status": "ACTIVO",
        }]

    def get_certification(self, record_id):
        return self.list_certifications()[0] if int(record_id) == 51 else None

    def list_technical_equipment(self, **_kwargs):
        return [{
            "id_equipment": 61, "code": "EQ-01", "name": "Filtro prensa",
            "equipment_type": "Filtrado", "manufacturer": "Andritz",
            "model": "FP", "description": "Equipo de proceso", "status": "ACTIVO",
            "created_at_legacy": "2026-01-01",
        }]

    def get_technical_equipment(self, record_id):
        return self.list_technical_equipment()[0] if int(record_id) == 61 else None

    def list_technical_activities(self, **_kwargs):
        return [{
            "id_activity": 71, "code": "ACT-01", "name": "Cambio de placas",
            "activity_type": "Mantenimiento", "criticality": "ALTA",
            "description": "Actividad crítica", "status": "ACTIVO",
            "created_at_legacy": "2026-01-01",
        }]

    def get_technical_activity(self, record_id):
        return self.list_technical_activities()[0] if int(record_id) == 71 else None

    def list_central_users(self):
        return [{
            "id_user": 1, "username": "admin", "first_names": "Edwin",
            "last_names": "Chávez", "email": "", "status": "ACTIVO",
            "created_at_legacy": "2026-01-01", "last_access_legacy": "2026-07-25",
            "role": "ADMINISTRADOR",
        }]

    def list_central_roles(self):
        return [{
            "id_role": 1, "code": "ADMINISTRADOR", "name": "Administrador",
            "description": "Acceso total", "status": "ACTIVO",
        }]

    def list_central_audit(self, **_kwargs):
        return [{
            "created_at": "2026-07-25T12:00:00", "username": "admin",
            "module": "API CENTRAL", "action": "AUTH_LOGIN", "entity": "",
            "record_id": "", "detail": "Ingreso correcto", "device_code": "MAC-1",
        }]


class ArquitecturaCentralEtapa7Tests(unittest.TestCase):
    def setUp(self):
        self.fake = FakeCentralClient()
        CentralSession.install_test_client(self.fake)
        self.central_config = SimpleNamespace(
            is_central=True,
            allows_central_writes=False,
        )
        from services.connection_config import ConnectionConfigService
        self.patches = [
            patch.object(WorkforceCentralGateway, "config", return_value=self.central_config),
            patch.object(TechnicalCentralGateway, "config", return_value=self.central_config),
            patch.object(ConnectionConfigService, "load", return_value=self.central_config),
        ]
        for item in self.patches:
            item.start()

    def tearDown(self):
        for item in reversed(self.patches):
            item.stop()
        CentralSession.logout()

    def test_version_etapa7(self):
        self.assertEqual(VERSION, "4.0.0")
        self.assertEqual(DISPLAY_VERSION, "Desktop 4.0 · Alineado con Web/PWA 5.0")
        self.assertEqual(CENTRAL_ARCHITECTURE_VERSION, "3.0-alpha11")

    def test_gateway_nucleo_operativo_mapea_tuplas_gui(self):
        proyecto = WorkforceCentralGateway.projects()[0]
        colaborador = WorkforceCentralGateway.collaborators()[0]
        experiencia = WorkforceCentralGateway.participations()[0]
        certificacion = WorkforceCentralGateway.certifications()[0]
        self.assertEqual(proyecto[4:6], ("PR-001", "Proyecto central"))
        self.assertEqual(colaborador[1:5], ("12345678", "Ana", "Pérez", "López"))
        self.assertEqual(experiencia[4], "12345678 - Pérez López Ana")
        self.assertEqual(certificacion[3:5], ("SOL-4G", "Soldadura 4G"))

    def test_gateway_catalogo_tecnico_mapea_tuplas_gui(self):
        equipo = TechnicalCentralGateway.equipment()[0]
        actividad = TechnicalCentralGateway.activities()[0]
        self.assertEqual(equipo[1:4], ("EQ-01", "Filtro prensa", "Filtrado"))
        self.assertEqual(actividad[1:5], ("ACT-01", "Cambio de placas", "Mantenimiento", "ALTA"))

    def test_administracion_central_consulta_usuarios_roles_y_auditoria(self):
        self.assertEqual(WorkforceCentralGateway.users()[0]["rol"], "ADMINISTRADOR")
        self.assertEqual(WorkforceCentralGateway.roles()[0]["codigo"], "ADMINISTRADOR")
        self.assertEqual(WorkforceCentralGateway.audit()[0]["accion"], "AUTH_LOGIN")

    def test_prueba_central_bloquea_escrituras(self):
        with self.assertRaises(CentralWorkforceReadOnlyError):
            WorkforceCentralGateway.create_collaborator({"dni": "12345678"})
        with self.assertRaises(CentralWorkforceReadOnlyError):
            TechnicalCentralGateway.create_equipment({"code": "EQ-X", "name": "X"})

    def test_controladores_centrales_no_instancian_modelos_sqlite(self):
        with patch("controllers.catalogo_tecnico.Equipo", side_effect=AssertionError("SQLite")), patch(
            "controllers.catalogo_tecnico.ActividadTecnica", side_effect=AssertionError("SQLite")
        ), patch("controllers.colaboradores.Colaborador", side_effect=AssertionError("SQLite")), patch(
            "controllers.proyectos.Proyecto", side_effect=AssertionError("SQLite")
        ), patch("controllers.participaciones.Participacion", side_effect=AssertionError("SQLite")), patch(
            "controllers.seguridad.Seguridad", side_effect=AssertionError("SQLite")
        ):
            from controllers.catalogo_tecnico import ControllerCatalogoTecnico
            from controllers.colaboradores import ControllerColaboradores
            from controllers.participaciones import ControllerParticipaciones
            from controllers.proyectos import ControllerProyectos
            from controllers.seguridad import ControllerSeguridad

            self.assertIsNone(ControllerCatalogoTecnico().equipos)
            self.assertIsNone(ControllerColaboradores().modelo)
            self.assertIsNone(ControllerProyectos().modelo)
            self.assertIsNone(ControllerParticipaciones().modelo)
            self.assertIsNone(ControllerSeguridad().modelo)

    def test_menu_central_habilita_nucleo_etapa7(self):
        source = (Path(__file__).resolve().parents[1] / "views" / "principal.py").read_text(encoding="utf-8")
        for module in (
            "catalogo_tecnico", "colaboradores", "proyectos", "participaciones",
            "certificaciones", "administracion",
        ):
            self.assertIn(f'"{module}"', source)

    def test_script_migracion_etapa7_existe(self):
        script = Path(__file__).resolve().parents[1] / "scripts" / "migrar_etapa7_postgresql_macos.sh"
        self.assertTrue(script.is_file())
        self.assertIn("migrar_a_postgresql_local_macos.sh", script.read_text(encoding="utf-8"))


@unittest.skipUnless(SERVER_DEPS, "Dependencias de servidor no instaladas")
class ArquitecturaCentralEtapa7ServerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.server_dir = self.root / "server"
        self.legacy = self.root / "legacy.db"
        self.env = patch.dict(os.environ, {
            "MAININ_SERVER_DATA_DIR": str(self.server_dir),
            "MAININ_DATABASE_URL": f"sqlite:///{(self.server_dir / 'central.db').as_posix()}",
            "MAININ_LEGACY_SQLITE_PATH": str(self.legacy),
            "MAININ_JWT_SECRET": "a" * 64,
            "MAININ_REQUIRE_APPROVED_DEVICES": "false",
        }, clear=False)
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def _technical_legacy(self):
        with sqlite3.connect(self.legacy) as con:
            con.executescript('''
                CREATE TABLE Equipo(
                    idEquipo INTEGER PRIMARY KEY, codigo TEXT, nombre TEXT,
                    tipoEquipo TEXT, fabricante TEXT, modelo TEXT,
                    descripcion TEXT, estado TEXT, fechaCreacion TEXT
                );
                CREATE TABLE Actividad(
                    idActividad INTEGER PRIMARY KEY, codigo TEXT, nombre TEXT,
                    tipoActividad TEXT, criticidad TEXT, descripcion TEXT,
                    estado TEXT, fechaCreacion TEXT
                );
                INSERT INTO Equipo VALUES(1,'EQ-01','Filtro prensa','Filtrado','Andritz','FP','Equipo','ACTIVO','2026-01-01');
                INSERT INTO Actividad VALUES(1,'ACT-01','Cambio de placas','Mantenimiento','ALTA','Actividad','ACTIVO','2026-01-01');
            ''')

    def test_migrador_carga_equipos_y_actividades_idempotente(self):
        from server.database import CentralDatabase
        from server.migration import LegacySQLiteMigrator
        from server.models import CentralEquipment, CentralTechnicalActivity
        from server.settings import ServerSettings

        self._technical_legacy()
        db = CentralDatabase(ServerSettings.load(data_dir=self.server_dir))
        migrator = LegacySQLiteMigrator(db, self.legacy)
        first = migrator.migrate(dry_run=False)
        second = migrator.migrate(dry_run=False)
        self.assertEqual(first.tables["Equipo"]["written"], 1)
        self.assertEqual(second.tables["Actividad"]["written"], 1)
        with db.session() as session:
            self.assertEqual(len(session.scalars(select(CentralEquipment)).all()), 1)
            self.assertEqual(len(session.scalars(select(CentralTechnicalActivity)).all()), 1)

    def test_api_alpha7_expone_catalogo_tecnico_y_auditoria(self):
        from server.app import create_app
        from server.database import CentralDatabase
        from server.models import (
            CentralEquipment, CentralPermission, CentralRole, CentralRolePermission,
            CentralTechnicalActivity, CentralUser, CentralUserRole,
        )
        from server.settings import ServerSettings

        settings = ServerSettings.load(data_dir=self.server_dir)
        db = CentralDatabase(settings)
        db.initialize()
        with db.session() as session:
            session.add(CentralRole(id_role=1, code="ADMINISTRADOR", name="Administrador", description="", status="ACTIVO"))
            session.add(CentralPermission(id_permission=1, code="SISTEMA.ADMIN", name="Admin", module="SISTEMA", status="ACTIVO"))
            session.add(CentralUser(
                id_user=1, username="admin", password_hash=PasswordService.generar_hash("ClaveSegura123"),
                first_names="Edwin", last_names="Chávez", email="", status="ACTIVO",
                must_change_password=False, failed_attempts=0, locked_until="",
                created_at_legacy="2026-01-01", last_access_legacy="",
            ))
            session.add(CentralUserRole(id_user=1, id_role=1))
            session.add(CentralRolePermission(id_role=1, id_permission=1))
            session.add(CentralEquipment(id_equipment=1, code="EQ-01", name="Filtro prensa", equipment_type="Filtrado", manufacturer="", model="", description="", status="ACTIVO", created_at_legacy=""))
            session.add(CentralTechnicalActivity(id_activity=1, code="ACT-01", name="Cambio de placas", activity_type="Mantenimiento", criticality="ALTA", description="", status="ACTIVO", created_at_legacy=""))

        with TestClient(create_app(settings)) as client:
            health = client.get("/api/v1/health")
            self.assertEqual(health.status_code, 200)
            self.assertEqual(health.json()["api_version"], "3.0-alpha11")
            login = client.post("/api/v1/auth/login", json={
                "username": "admin", "password": "ClaveSegura123",
                "device": {"code": "DEVICE-ETAPA7", "name": "Prueba", "operating_system": "test", "app_version": API_APP_VERSION},
            })
            self.assertEqual(login.status_code, 200, login.text)
            headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
            equipment = client.get("/api/v1/technical/equipment", headers=headers)
            activities = client.get("/api/v1/technical/activities", headers=headers)
            audit = client.get("/api/v1/security/audit", headers=headers)
            self.assertEqual(equipment.status_code, 200, equipment.text)
            self.assertEqual(activities.status_code, 200, activities.text)
            self.assertEqual(audit.status_code, 200, audit.text)
            self.assertEqual(equipment.json()[0]["code"], "EQ-01")
            self.assertEqual(activities.json()[0]["criticality"], "ALTA")
            self.assertTrue(any(item["action"] == "AUTH_LOGIN" for item in audit.json()))


if __name__ == "__main__":
    unittest.main(verbosity=2)
