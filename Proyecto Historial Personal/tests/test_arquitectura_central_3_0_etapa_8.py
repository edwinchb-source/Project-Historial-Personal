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

try:
    from fastapi.testclient import TestClient
    SERVER_DEPS = True
except ImportError:
    SERVER_DEPS = False


class Stage8FakeClient:
    access_token = "stage8-token"

    def derived_snapshot(self):
        return {
            "clients": [{
                "id_client": 1, "code": "CLI-01", "name": "Cliente Central",
                "legal_name": "Cliente Central SAC", "tax_id": "20123456789",
                "status": "ACTIVO", "created_at_legacy": "2026-01-01",
            }],
            "units": [{
                "id_unit": 1, "id_client": 1, "code": "UM-01", "name": "Unidad Central",
                "department": "Junín", "province": "Yauli", "district": "Morococha",
                "status": "ACTIVO",
            }],
            "contracts": [{
                "id_contract": 1, "id_client": 1, "code": "CO-01", "name": "Contrato Central",
                "contract_type": "Servicio", "start_date": "2026-01-01",
                "end_date": "2026-12-31", "status": "ACTIVO",
            }],
            "specialties": [{
                "id_specialty": 1, "code": "MEC", "name": "Mecánica",
                "description": "", "status": "ACTIVO", "created_at_legacy": "",
            }],
            "positions": [{
                "id_position": 1, "id_specialty": 1, "code": "TEC-MEC",
                "name": "Técnico mecánico", "category": "T1", "description": "",
                "status": "ACTIVO", "created_at_legacy": "",
            }],
            "equipment": [{
                "id_equipment": 1, "code": "EQ-01", "name": "Filtro prensa",
                "equipment_type": "Filtrado", "manufacturer": "", "model": "",
                "description": "", "status": "ACTIVO", "created_at_legacy": "",
            }],
            "activities": [{
                "id_activity": 1, "code": "ACT-01", "name": "Cambio de placas",
                "activity_type": "Mantenimiento", "criticality": "ALTA",
                "description": "", "status": "ACTIVO", "created_at_legacy": "",
            }],
            "projects": [{
                "id_project": 1, "id_contract": 1, "id_unit": 1, "id_client": 1,
                "code": "PR-01", "name": "Proyecto Central", "start_date": "2026-01-01",
                "end_date": "2026-02-01", "status": "ACTIVO",
                "contract": "Contrato Central", "unit": "Unidad Central",
            }],
            "collaborators": [{
                "id_collaborator": 1, "dni": "12345678", "first_names": "Ana",
                "paternal_last_name": "Pérez", "maternal_last_name": "López",
                "birth_date": "1990-01-01", "email": "ana@mainin.pe", "phone": "999111222",
                "mainin_join_date": "2025-01-01", "status": "ACTIVO",
            }],
            "participations": [{
                "id_participation": 1, "id_collaborator": 1, "id_project": 1,
                "id_position": 1, "dni": "12345678", "collaborator": "Pérez López Ana",
                "project": "Proyecto Central", "position": "Técnico mecánico",
                "start_date": "2026-01-01", "end_date": "2026-01-15",
                "days_worked": 15, "shift": "DÍA", "supervisor": "Supervisor Uno",
                "observations": "", "performance": "18", "status": "ACTIVO",
                "planner": "Planificador", "resident": "Residente", "exit_reason": "",
                "technical_rating": 18, "safety_rating": 18, "discipline_rating": 18,
                "recommended": "SI", "imported_activity": "Cambio de placas",
            }],
            "certification_types": [{
                "id_certification_type": 1, "code": "SOL-4G", "name": "Soldadura 4G",
                "category": "SOLDADURA", "requires_expiration": True,
                "description": "", "status": "ACTIVO",
            }],
            "certifications": [{
                "id_collaborator_certification": 1, "id_collaborator": 1,
                "id_certification_type": 1, "dni": "12345678",
                "collaborator": "Pérez López Ana", "type_code": "SOL-4G",
                "type_name": "Soldadura 4G", "category": "SOLDADURA", "level": "4G",
                "certificate_code": "CERT-1", "issuer": "Entidad",
                "issue_date": "2026-01-01", "expiration_date": "2027-01-01",
                "observations": "", "record_status": "ACTIVO",
            }],
        }

    def list_central_backups(self):
        return [{
            "name": "mainin_workforce_20260725_120000.dump",
            "size_bytes": 1234,
            "created_at": "2026-07-25T12:00:00+00:00",
            "engine": "postgresql",
        }]

    def create_central_backup(self):
        return self.list_central_backups()[0]


class ArquitecturaCentralEtapa8Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.env = patch.dict(os.environ, {
            "MAININ_WORKFORCE_DATA_DIR": str(self.root / "runtime"),
        }, clear=False)
        self.env.start()
        self.config = SimpleNamespace(
            is_central=True,
            is_test=True,
            allows_central_writes=False,
            api_url="http://127.0.0.1:8765",
        )
        self.config_patch = patch(
            "services.connection_config.ConnectionConfigService.load",
            return_value=self.config,
        )
        self.config_patch.start()
        CentralSession.install_test_client(Stage8FakeClient())

        from services.central_mirror import CentralReadOnlyMirror
        CentralReadOnlyMirror._last_refresh = 0.0
        CentralReadOnlyMirror._last_session_id = ""

    def tearDown(self):
        CentralSession.logout()
        self.config_patch.stop()
        self.env.stop()
        self.tmp.cleanup()

    def test_version_etapa8(self):
        self.assertEqual(VERSION, "4.0.0")
        self.assertEqual(DISPLAY_VERSION, "Desktop 4.0 · Alineado con Web/PWA 5.0")
        self.assertEqual(CENTRAL_ARCHITECTURE_VERSION, "3.0-alpha11")

    def test_espejo_central_es_separado_y_consistente(self):
        from services.central_mirror import CentralReadOnlyMirror
        from services.runtime_paths import database_path, exports_dir

        operational = database_path()
        mirror = CentralReadOnlyMirror.refresh(force=True)
        self.assertNotEqual(mirror.resolve(), operational.resolve())
        self.assertIn("central_cache", str(mirror))
        with sqlite3.connect(mirror) as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(db.execute("SELECT COUNT(*) FROM Colaborador").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM ParticipacionProyecto").fetchone()[0], 1)
        with CentralReadOnlyMirror.environment():
            self.assertEqual(database_path().resolve(), mirror.resolve())
            self.assertNotIn("central_cache", str(exports_dir()))

    def test_consultas_ranking_calidad_y_ficha_usan_snapshot_central(self):
        from controllers.calidad_datos import ControllerCalidadDatos
        from controllers.consultas import ControllerConsultas
        from controllers.ficha_colaborador import ControllerFichaColaborador
        from controllers.ranking import ControllerRanking

        consulta = ControllerConsultas()
        self.assertEqual(consulta.cargar_catalogos()["clientes"], ["Cliente Central"])
        self.assertEqual(consulta.buscar({})[0]["dni"], "12345678")
        ranking = ControllerRanking().generar({"limite": 10})
        self.assertEqual(ranking[0]["dni"], "12345678")
        calidad = ControllerCalidadDatos().analizar()
        self.assertIn("resumen", calidad)
        ficha = ControllerFichaColaborador().cargar(1)
        self.assertEqual(ficha["colaborador"]["dni"], "12345678")
        self.assertEqual(ficha["resumen"]["experiencias"], 1)

    def test_cuadrilla_planificador_reportes_e_importacion_central(self):
        from controllers.cuadrilla import ControllerCuadrilla
        from controllers.importacion import ControllerImportacion
        from controllers.planificador_cuadrillas import ControllerPlanificadorCuadrillas
        from controllers.reportes import ControllerReportes
        from services.workforce_central_gateway import CentralWorkforceReadOnlyError

        self.assertEqual(ControllerCuadrilla().listar_colaboradores()[0][1], "12345678")
        planner = ControllerPlanificadorCuadrillas()
        actividad = planner.validar_actividad({
            "codigo": "ACT-TEST", "nombre": "Actividad",
            "fecha_inicio": "2026-08-01", "fecha_fin": "2026-08-02",
            "turno": "DÍA", "criticidad": "MEDIA",
            "requerimientos": [{
                "cargo": "Técnico mecánico", "especialidad": "Mecánica",
                "cantidad": 1, "nivel_minimo": "T1",
            }],
        })
        self.assertEqual(actividad["codigo"], "ACT-TEST")
        self.assertEqual(ControllerReportes().listar_colaboradores()[0][1], "12345678")
        with self.assertRaises(CentralWorkforceReadOnlyError):
            ControllerImportacion().importar({"filas": [{}], "tipo": "COLABORADORES"})

    def test_respaldos_centrales_listables_y_restauracion_bloqueada(self):
        from controllers.backup import ControllerBackup
        from services.workforce_central_gateway import CentralWorkforceReadOnlyError

        controller = ControllerBackup()
        items = controller.listar()
        self.assertEqual(items[0].suffix, ".dump")
        self.assertEqual(controller.metadata(items[0])["engine"], "postgresql")
        self.assertEqual(controller.crear().name, items[0].name)
        with self.assertRaises(CentralWorkforceReadOnlyError):
            controller.restaurar(items[0])

    def test_menu_habilita_modulos_derivados_etapa8(self):
        source = (Path(__file__).resolve().parents[1] / "views" / "principal.py").read_text(encoding="utf-8")
        for module in (
            "importacion", "cuadrilla", "consultas", "ranking", "recomendador",
            "calidad_datos", "reportes", "backup",
        ):
            self.assertIn(f'"{module}"', source)

    def test_script_actualizacion_etapa8_existe(self):
        script = Path(__file__).resolve().parents[1] / "scripts" / "actualizar_etapa8_postgresql_macos.sh"
        self.assertTrue(script.is_file())
        text = script.read_text(encoding="utf-8")
        self.assertIn("crear_respaldo_postgresql_macos.sh", text)
        self.assertIn("iniciar_servidor_local_macos.sh", text)


@unittest.skipUnless(SERVER_DEPS, "Dependencias de servidor no instaladas")
class ArquitecturaCentralEtapa8ServerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.server_dir = self.root / "server"
        self.legacy = self.root / "legacy.db"
        self.env = patch.dict(os.environ, {
            "MAININ_SERVER_DATA_DIR": str(self.server_dir),
            "MAININ_DATABASE_URL": f"sqlite:///{(self.server_dir / 'central.db').as_posix()}",
            "MAININ_LEGACY_SQLITE_PATH": str(self.legacy),
            "MAININ_JWT_SECRET": "s" * 64,
            "MAININ_REQUIRE_APPROVED_DEVICES": "false",
        }, clear=False)
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def _seed_admin_and_data(self, settings):
        from server.database import CentralDatabase
        from server.models import (
            CentralClient, CentralCollaborator, CentralContract, CentralMiningUnit,
            CentralParticipation, CentralPermission, CentralPosition, CentralProject,
            CentralRole, CentralRolePermission, CentralSpecialty, CentralUser,
            CentralUserRole,
        )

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
            session.add(CentralClient(id_client=1, code="CLI", name="Cliente", legal_name="", tax_id="", status="ACTIVO", created_at_legacy=""))
            session.add(CentralMiningUnit(id_unit=1, id_client=1, code="UM", name="Unidad", department="", province="", district="", status="ACTIVO"))
            session.add(CentralContract(id_contract=1, id_client=1, code="CO", name="Contrato", contract_type="", start_date="", end_date="", status="ACTIVO"))
            session.add(CentralSpecialty(id_specialty=1, code="MEC", name="Mecánica", description="", status="ACTIVO", created_at_legacy=""))
            session.add(CentralPosition(id_position=1, id_specialty=1, code="TEC", name="Técnico", category="T1", description="", status="ACTIVO", created_at_legacy=""))
            session.add(CentralProject(id_project=1, id_contract=1, id_unit=1, code="P1", name="Proyecto", start_date="", end_date="", status="ACTIVO"))
            session.add(CentralCollaborator(id_collaborator=1, dni="12345678", first_names="Ana", paternal_last_name="Pérez", maternal_last_name="", birth_date="", email="", phone="", mainin_join_date="", status="ACTIVO"))
            session.add(CentralParticipation(
                id_participation=1, id_collaborator=1, id_project=1, id_position=1,
                start_date="2026-01-01", end_date="2026-01-02", days_worked=2,
                shift="DÍA", supervisor="Supervisor", observations="", performance="18",
                status="ACTIVO", created_at_legacy="", planner="", resident="",
                exit_reason="", technical_rating=18, safety_rating=18,
                discipline_rating=18, recommended="SI", imported_activity="",
            ))
        return db

    def test_api_alpha8_snapshot_y_respaldo(self):
        from server.app import create_app
        from server.settings import ServerSettings

        settings = ServerSettings.load(data_dir=self.server_dir)
        self._seed_admin_and_data(settings)
        with TestClient(create_app(settings)) as client:
            login = client.post("/api/v1/auth/login", json={
                "username": "admin", "password": "ClaveSegura123",
                "device": {"code": "DEVICE-STAGE8", "name": "Test", "operating_system": "test", "app_version": API_APP_VERSION},
            })
            self.assertEqual(login.status_code, 200, login.text)
            headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
            health = client.get("/api/v1/health")
            self.assertEqual(health.json()["api_version"], "3.0-alpha11")
            snapshot = client.get("/api/v1/derived/snapshot", headers=headers)
            self.assertEqual(snapshot.status_code, 200, snapshot.text)
            self.assertEqual(snapshot.json()["collaborators"][0]["dni"], "12345678")
            backup = client.post("/api/v1/backups", headers=headers)
            self.assertEqual(backup.status_code, 201, backup.text)
            self.assertTrue(backup.json()["name"].endswith(".db"))
            listed = client.get("/api/v1/backups", headers=headers)
            self.assertEqual(listed.status_code, 200, listed.text)
            self.assertGreaterEqual(len(listed.json()), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
