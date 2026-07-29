import sqlite3
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook

from services.importador_experiencias_masivo import ImportadorExperienciasMasivo


class ImportacionExperienciasMasivaTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ruta_bd = Path(self.tmp.name) / "test.db"
        self.ruta_excel = Path(self.tmp.name) / "experiencias.xlsx"
        self._crear_bd()

    def tearDown(self):
        self.tmp.cleanup()

    def _crear_bd(self):
        con = sqlite3.connect(self.ruta_bd)
        con.executescript(
            """
            CREATE TABLE Colaborador(
                idColaborador INTEGER PRIMARY KEY AUTOINCREMENT,
                dni TEXT NOT NULL,
                nombres TEXT NOT NULL,
                apellidoPaterno TEXT NOT NULL,
                apellidoMaterno TEXT,
                estado TEXT
            );
            CREATE TABLE Proyecto(
                idProyecto INTEGER PRIMARY KEY AUTOINCREMENT,
                codigoProyecto TEXT,
                nombreProyecto TEXT,
                estado TEXT
            );
            CREATE TABLE Cargo(
                idCargo INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo TEXT,
                nombre TEXT,
                estado TEXT
            );
            CREATE TABLE ParticipacionProyecto(
                idParticipacion INTEGER PRIMARY KEY AUTOINCREMENT,
                idColaborador INTEGER NOT NULL,
                idProyecto INTEGER NOT NULL,
                idCargo INTEGER NOT NULL,
                fechaInicio TEXT NOT NULL,
                fechaFin TEXT,
                diasTrabajados INTEGER,
                turno TEXT,
                supervisor TEXT,
                observaciones TEXT,
                desempeno TEXT,
                estado TEXT DEFAULT 'ACTIVO',
                planificador TEXT,
                residente TEXT,
                motivoSalida TEXT,
                calificacionTecnica INTEGER,
                calificacionSeguridad INTEGER,
                calificacionDisciplina INTEGER,
                recomendado TEXT
            );
            """
        )
        con.execute(
            "INSERT INTO Colaborador(dni,nombres,apellidoPaterno,apellidoMaterno,estado) VALUES (?,?,?,?,?)",
            ("41079893", "EDWIN", "CHAVEZ", "BENAVIDES", "ACTIVO"),
        )
        con.execute(
            "INSERT INTO Proyecto(codigoProyecto,nombreProyecto,estado) VALUES (?,?,?)",
            ("P001", "SERVICIO DE PRUEBA", "ACTIVO"),
        )
        con.execute(
            "INSERT INTO Cargo(codigo,nombre,estado) VALUES (?,?,?)",
            ("SOLD6G", "SOLDADOR 6G", "ACTIVO"),
        )
        con.commit()
        con.close()

    def _crear_excel(self, filas):
        wb = Workbook()
        ws = wb.active
        ws.title = "EXPERIENCIAS"
        ws.append([
            "DNI", "APELLIDOS_Y_NOMBRES", "CODIGO_PROYECTO",
            "CODIGO_CARGO", "FECHA_INICIO", "FECHA_FIN",
            "DIAS_TRABAJADOS", "TURNO", "SUPERVISOR",
            "ACTIVIDAD", "DESEMPENO", "OBSERVACIONES",
        ])
        for fila in filas:
            ws.append(fila)
        wb.save(self.ruta_excel)

    @staticmethod
    def fila(actividad="CAMBIO DE LINERS", desempeno=18):
        return [
            "41079893", "CHAVEZ BENAVIDES EDWIN", "P001", "SOLD6G",
            "01-07-2026", "14-07-2026", 14, "DIA", "ROGER GELLO",
            actividad, desempeno, "PRUEBA",
        ]

    def test_duplicado_exactamente_igual_solo_considera_primera_fila(self):
        self._crear_excel([self.fila(), self.fila()])
        servicio = ImportadorExperienciasMasivo(self.ruta_bd)
        analisis = servicio.analizar(self.ruta_excel)
        self.assertEqual(analisis["validos"], 1)
        self.assertEqual(analisis["duplicados_excel"], 1)
        self.assertEqual(
            analisis["filas"][1]["accion"],
            servicio.ACCION_DUPLICADO_EXCEL,
        )

    def test_misma_fecha_actividad_diferente_es_superposicion(self):
        self._crear_excel([self.fila(), self.fila("REPARACION DE CHUTE")])
        servicio = ImportadorExperienciasMasivo(self.ruta_bd)
        analisis = servicio.analizar(self.ruta_excel)
        self.assertEqual(analisis["validos"], 1)
        self.assertEqual(analisis["observados"], 1)

        autorizado = servicio.analizar(
            self.ruta_excel,
            permitir_superposiciones=True,
        )
        self.assertEqual(autorizado["validos"], 2)
        self.assertEqual(autorizado["superposiciones_autorizadas"], 1)

    def test_duplicado_existente_en_base_no_se_importa(self):
        servicio = ImportadorExperienciasMasivo(self.ruta_bd)
        con = sqlite3.connect(self.ruta_bd)
        con.execute(
            """
            INSERT INTO ParticipacionProyecto(
                idColaborador,idProyecto,idCargo,fechaInicio,fechaFin,
                diasTrabajados,turno,supervisor,observaciones,desempeno,
                estado,actividadImportada
            ) VALUES (1,1,1,'2026-07-01','2026-07-14',14,'DIA',
                      'ROGER GELLO','PRUEBA',18,'ACTIVO','CAMBIO DE LINERS')
            """
        )
        con.commit()
        con.close()

        self._crear_excel([self.fila()])
        analisis = servicio.analizar(self.ruta_excel)
        self.assertEqual(analisis["validos"], 0)
        self.assertEqual(analisis["duplicados_base"], 1)


if __name__ == "__main__":
    unittest.main()
