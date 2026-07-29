from __future__ import annotations

from collections import Counter
from pathlib import Path
import tempfile
import unittest

from openpyxl import load_workbook

from reports.planificador_cuadrillas_excel import ReportePlanificadorCuadrillasExcel
from services.availability_engine import AvailabilityEngine
from services.compatibility_engine import CompatibilityEngine
from services.experience_engine import ExperienceEngine
from services.planificador_cuadrillas import PlanificadorCuadrillasService


def candidato(
    dni="12345678",
    nombre="Técnico de prueba",
    categoria="T1",
    cargo="Técnico Mecánico",
    especialidad="Mecánica",
    participaciones=8,
    dias=300,
    desempeno=18,
):
    base = {
        "id": f"CAN-{dni}",
        "dni": dni,
        "nombre": nombre,
        "encontrado": True,
        "estado_bd": "ACTIVO",
        "categoria": categoria,
        "categoria_auto": categoria,
        "fuente_categoria": "EXCEL",
        "cargo_excel": cargo,
        "especialidad_excel": especialidad,
        "observacion_excel": "",
        "participaciones": participaciones,
        "dias": dias,
        "desempeno": desempeno,
        "cargos": {cargo: participaciones} if cargo else {},
        "especialidades": {especialidad: participaciones} if especialidad else {},
        "clientes": {"Chinalco": 4},
        "unidades": {"Toromocho": 4},
        "texto_historial": "Molino SAG cambio de liners Chinalco Toromocho",
        "asignaciones": [],
    }
    base.update(ExperienceEngine.enriquecer(base))
    return base


def actividad(
    identificador="ACT-1",
    inicio="01-08-2026",
    fin="03-08-2026",
    turno="DIA",
):
    return {
        "id": identificador,
        "codigo": identificador,
        "nombre": "Cambio de liners Molino SAG",
        "descripcion": "Desmontaje y montaje de revestimientos",
        "fecha_inicio": inicio,
        "fecha_fin": fin,
        "turno": turno,
        "cliente": "Chinalco",
        "unidad": "Toromocho",
        "area": "Molienda",
        "criticidad": "ALTA",
        "observaciones": "",
        "requerimientos": [
            {
                "id": f"REQ-{identificador}",
                "cargo": "Técnico Mecánico",
                "especialidad": "Mecánica",
                "cantidad": 1,
                "nivel_minimo": "T2",
            }
        ],
    }


class ExperienceEngineTest(unittest.TestCase):
    def test_categorias_por_participaciones(self):
        self.assertEqual(ExperienceEngine.clasificar_por_participaciones(12), "LIDER")
        self.assertEqual(ExperienceEngine.clasificar_por_participaciones(8), "T1")
        self.assertEqual(ExperienceEngine.clasificar_por_participaciones(5), "T2")
        self.assertEqual(ExperienceEngine.clasificar_por_participaciones(2), "T3")
        self.assertEqual(ExperienceEngine.clasificar_por_participaciones(0), "T4")

    def test_score_operativo_y_confianza_en_rango(self):
        datos = candidato()
        self.assertGreaterEqual(datos["score_operativo"], 0)
        self.assertLessEqual(datos["score_operativo"], 100)
        self.assertGreaterEqual(datos["confianza_datos"], 0)
        self.assertLessEqual(datos["confianza_datos"], 100)


class AvailabilityEngineTest(unittest.TestCase):
    def test_mismo_periodo_y_mismo_turno_conflictivo(self):
        can = candidato()
        can["asignaciones"] = [
            {
                "fecha_inicio": "2026-08-01",
                "fecha_fin": "2026-08-03",
                "turno": "DIA",
            }
        ]
        self.assertTrue(AvailabilityEngine.tiene_conflicto(can, actividad()))

    def test_mismo_periodo_turnos_distintos_permitido(self):
        can = candidato()
        can["asignaciones"] = [
            {
                "fecha_inicio": "2026-08-01",
                "fecha_fin": "2026-08-03",
                "turno": "NOCHE",
            }
        ]
        self.assertFalse(AvailabilityEngine.tiene_conflicto(can, actividad()))


class CompatibilityEngineTest(unittest.TestCase):
    def test_candidato_compatible_supera_incompatible(self):
        motor = CompatibilityEngine()
        req = actividad()["requerimientos"][0]
        bueno = candidato()
        malo = candidato(
            dni="87654321",
            cargo="Electricista",
            especialidad="Electricidad",
            participaciones=8,
            dias=300,
            desempeno=18,
        )
        evaluacion_buena = motor.evaluar_candidato(
            bueno, actividad(), req, Counter()
        )
        evaluacion_mala = motor.evaluar_candidato(
            malo, actividad(), req, Counter()
        )
        self.assertGreater(
            evaluacion_buena["compatibilidad"],
            evaluacion_mala["compatibilidad"],
        )
        self.assertEqual(evaluacion_buena["riesgo"], "BAJO")

    def test_confianza_mayor_con_mas_evidencia(self):
        con_historial = candidato(participaciones=10, dias=500)
        sin_historial = candidato(
            dni="87654321",
            participaciones=0,
            dias=0,
            desempeno=0,
            cargo="",
            especialidad="",
            categoria="T4",
        )
        self.assertGreater(
            con_historial["confianza_datos"],
            sin_historial["confianza_datos"],
        )


class PlannerIntegrationTest(unittest.TestCase):
    def test_no_repite_en_periodo_conflictivo_y_reutiliza_despues(self):
        servicio = PlanificadorCuadrillasService()
        actividades = [
            actividad("ACT-A", "01-08-2026", "03-08-2026", "DIA"),
            actividad("ACT-B", "01-08-2026", "03-08-2026", "DIA"),
            actividad("ACT-C", "04-08-2026", "05-08-2026", "DIA"),
        ]
        resultado = servicio.distribuir(actividades, [candidato()])
        self.assertEqual(len(resultado["asignaciones"]), 2)
        self.assertEqual(len(resultado["vacantes"]), 1)
        codigos = {a["actividad_codigo"] for a in resultado["asignaciones"]}
        self.assertIn("ACT-A", codigos)
        self.assertIn("ACT-C", codigos)
        for asignacion in resultado["asignaciones"]:
            self.assertIn("compatibilidad", asignacion)
            self.assertIn("confianza", asignacion)
            self.assertIn("riesgo", asignacion)

    def test_exportacion_contiene_metricas_del_motor(self):
        servicio = PlanificadorCuadrillasService()
        resultado = servicio.distribuir([actividad()], [candidato()])
        plan = {
            "nombre_plan": "Prueba",
            "descripcion_plan": "Prueba de exportación",
            **resultado,
        }
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "plan.xlsx"
            ReportePlanificadorCuadrillasExcel().exportar(ruta, plan)
            libro = load_workbook(ruta, read_only=True)
            hoja = libro["Distribución por actividad"]
            encabezados = [celda.value for celda in hoja[1]]
            self.assertIn("Compatibilidad", encabezados)
            self.assertIn("Confianza", encabezados)
            self.assertIn("Riesgo", encabezados)
            libro.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
