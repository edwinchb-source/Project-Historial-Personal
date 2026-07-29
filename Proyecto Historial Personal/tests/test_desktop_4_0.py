from __future__ import annotations

from datetime import date
from pathlib import Path
import tempfile
import unittest

from services.desktop_plan_adapter import DesktopPlanAdapter
from services.management_report_service import ManagementReportService


class DesktopPlanAdapterTests(unittest.TestCase):
    def test_desktop_plan_is_saved_in_shared_canonical_shape(self):
        state = {
            "nombre_plan": "PDP prueba",
            "descripcion_plan": "",
            "actividades": [
                {
                    "id": "ACT-1",
                    "codigo": "A-01",
                    "nombre": "Filtro prensa",
                    "fecha_inicio": "2026-08-01",
                    "fecha_fin": "2026-08-03",
                    "turno": "DIA",
                    "area": "Mecánica",
                    "criticidad": "ALTA",
                    "requerimientos": [
                        {
                            "id": "REQ-1",
                            "cargo": "Técnico mecánico",
                            "especialidad": "Mecánica",
                            "cantidad": 2,
                        }
                    ],
                }
            ],
            "candidatos": [
                {
                    "id_colaborador": 10,
                    "dni": "12345678",
                    "nombre": "Persona de prueba",
                }
            ],
            "asignaciones": [
                {
                    "id": "ASI-1",
                    "actividad_id": "ACT-1",
                    "requerimiento_id": "REQ-1",
                    "dni": "12345678",
                    "colaborador": "Persona de prueba",
                    "compatibilidad": 92,
                }
            ],
            "candidatos_observados": [],
            "vacantes": [],
            "resumen": {},
        }
        snapshot = DesktopPlanAdapter.to_snapshot(state)
        self.assertEqual(snapshot["schema_version"], "desktop-4.0")
        self.assertEqual(snapshot["activities"][0]["quantity"], 2)
        self.assertEqual(snapshot["assignments"][0]["id_collaborator"], 10)
        self.assertEqual(
            snapshot["assignments"][0]["activity"]["id"],
            snapshot["activities"][0]["id"],
        )
        restored = DesktopPlanAdapter.from_snapshot(snapshot)
        self.assertEqual(restored["actividades"][0]["codigo"], "A-01")
        self.assertEqual(restored["asignaciones"][0]["dni"], "12345678")


class ManagementReportTests(unittest.TestCase):
    def setUp(self):
        self.snapshot = {
            "clients": [{"id_client": 1, "name": "Cliente"}],
            "units": [{"id_unit": 2, "id_client": 1, "name": "Unidad"}],
            "projects": [
                {
                    "id_project": 3,
                    "id_client": 1,
                    "id_unit": 2,
                    "name": "Proyecto",
                }
            ],
            "collaborators": [
                {"id_collaborator": 10, "dni": "12345678", "full_name": "Persona"}
            ],
            "participations": [
                {
                    "id_collaborator": 10,
                    "id_project": 3,
                    "project": "Proyecto",
                    "position": "Técnico",
                    "days_worked": 12,
                    "performance": 4,
                    "status": "ACTIVO",
                }
            ],
        }

    def test_report_excludes_drafts_from_coverage(self):
        plans = [
            {"id_plan": 1, "code": "P1", "status": "BORRADOR"},
            {"id_plan": 2, "code": "P2", "status": "APROBADO"},
        ]
        details = [
            {
                "id_plan": 2,
                "code": "P2",
                "status": "APROBADO",
                "snapshot": {
                    "activities": [{"id": "A", "name": "Actividad", "quantity": 2}],
                    "assignments": [
                        {
                            "id_collaborator": 10,
                            "activity": {"id": "A", "name": "Actividad"},
                        }
                    ],
                },
            }
        ]
        enablements = [
            {
                "dni": "12345678",
                "collaborator": "Persona",
                "enablement_type": "EMO",
                "expiry_date": "2026-07-20",
                "status": "ACTIVO",
            },
            {
                "dni": "12345678",
                "collaborator": "Persona",
                "enablement_type": "SCTR",
                "expiry_date": "2026-08-10",
                "status": "ACTIVO",
            },
        ]
        report = ManagementReportService.build(
            self.snapshot,
            plans,
            details,
            enablements,
            today=date(2026, 7, 26),
            expiry_horizon_days=30,
        )
        self.assertEqual(report["required"], 2)
        self.assertEqual(report["assigned"], 1)
        self.assertEqual(report["vacancies"], 1)
        self.assertEqual(report["coverage"], 50)
        self.assertEqual(len(report["expired_documents"]), 1)
        self.assertEqual(len(report["near_expiry_documents"]), 1)

    def test_csv_export_uses_excel_compatible_separator(self):
        report = ManagementReportService.build(
            self.snapshot,
            [],
            [],
            [],
            today=date(2026, 7, 26),
        )
        with tempfile.TemporaryDirectory() as temp:
            output = ManagementReportService.export_csv(
                Path(temp) / "report.csv", report
            )
            content = output.read_text(encoding="utf-8-sig")
        self.assertIn("REPORTE GERENCIAL WORKFORCE PLANNER", content)
        self.assertIn("Fecha de corte;", content)


if __name__ == "__main__":
    unittest.main()
