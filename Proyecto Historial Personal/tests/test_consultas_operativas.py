import sqlite3
import tempfile
import unittest
from pathlib import Path

from models.consulta_operativa import ConsultaOperativa
from reports.consultas_operativas_excel import (
    generar_bolsa_planificador_excel,
    generar_consulta_operativa_excel,
)


class ConexionTemporal:
    def __init__(self, ruta):
        self.ruta = ruta

    def conectar(self):
        return sqlite3.connect(self.ruta)


class TestConsultasOperativas(unittest.TestCase):
    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory()
        self.ruta = Path(self.temporal.name) / "prueba.db"
        conexion = sqlite3.connect(self.ruta)
        conexion.executescript(
            """
            CREATE TABLE Colaborador (
                idColaborador INTEGER PRIMARY KEY, dni TEXT, nombres TEXT,
                apellidoPaterno TEXT, apellidoMaterno TEXT, estado TEXT
            );
            CREATE TABLE Especialidad (
                idEspecialidad INTEGER PRIMARY KEY, nombre TEXT
            );
            CREATE TABLE Cargo (
                idCargo INTEGER PRIMARY KEY, idEspecialidad INTEGER, nombre TEXT
            );
            CREATE TABLE Cliente (
                idCliente INTEGER PRIMARY KEY, nombre TEXT
            );
            CREATE TABLE UnidadMinera (
                idUnidad INTEGER PRIMARY KEY, nombre TEXT
            );
            CREATE TABLE Contrato (
                idContrato INTEGER PRIMARY KEY, idCliente INTEGER, codigo TEXT
            );
            CREATE TABLE Proyecto (
                idProyecto INTEGER PRIMARY KEY, idContrato INTEGER, idUnidad INTEGER,
                codigoProyecto TEXT, nombre TEXT
            );
            CREATE TABLE ParticipacionProyecto (
                idParticipacion INTEGER PRIMARY KEY, idColaborador INTEGER,
                idProyecto INTEGER, idCargo INTEGER, fechaInicio TEXT, fechaFin TEXT,
                diasTrabajados INTEGER, turno TEXT, supervisor TEXT,
                observaciones TEXT, desempeno TEXT
            );
            INSERT INTO Colaborador VALUES
                (1, '41079893', 'Edwin', 'Chavez', 'Benavides', 'ACTIVO'),
                (2, '70000002', 'Carlos', 'Ramos', 'Diaz', 'ACTIVO'),
                (3, '70000003', 'Luis', 'Perez', 'Torres', 'ACTIVO');
            INSERT INTO Especialidad VALUES (1, 'Mecánica'), (2, 'Soldadura');
            INSERT INTO Cargo VALUES (1, 1, 'Técnico Mecánico'), (2, 2, 'Soldador');
            INSERT INTO Cliente VALUES (1, 'Chinalco'), (2, 'Quellaveco');
            INSERT INTO UnidadMinera VALUES (1, 'Toromocho'), (2, 'Quellaveco');
            INSERT INTO Contrato VALUES (1, 1, 'CTR-01'), (2, 2, 'CTR-02');
            INSERT INTO Proyecto VALUES
                (1, 1, 1, 'P-001', 'Cambio de liners Molino SAG'),
                (2, 2, 2, 'P-002', 'Mantenimiento de fajas');
            INSERT INTO ParticipacionProyecto VALUES
                (1, 1, 1, 1, '2026-01-01', '2026-01-10', 10, 'DIA', 'Roger Gello', 'Molino SAG', '18'),
                (2, 1, 2, 1, '2026-02-01', '2026-02-05', 5, 'DIA', 'Juan Torres', 'Fajas', '17'),
                (3, 2, 1, 2, '2026-03-01', '2026-03-10', 10, 'NOCHE', 'Roger Gello', 'Soldadura', '15');
            """
        )
        conexion.commit()
        conexion.close()
        self.modelo = ConsultaOperativa()
        self.modelo.bd = ConexionTemporal(self.ruta)

    def tearDown(self):
        self.temporal.cleanup()

    def test_nombre_apellidos_primero_y_metricas(self):
        resultados = self.modelo.buscar({"estado": "ACTIVO", "orden": "SCORE"})
        edwin = next(item for item in resultados if item["dni"] == "41079893")
        self.assertEqual(edwin["colaborador"], "Chavez Benavides Edwin")
        self.assertEqual(edwin["participaciones"], 2)
        self.assertEqual(edwin["categoria"], "T3")
        self.assertGreater(edwin["score_operativo"], 0)

    def test_filtros_combinados_en_misma_experiencia(self):
        resultados = self.modelo.buscar({
            "cliente": "Chinalco",
            "cargo": "Técnico Mecánico",
            "min_desempeno": "17",
            "estado": "ACTIVO",
        })
        self.assertEqual([item["dni"] for item in resultados], ["41079893"])

    def test_disponibilidad_por_fecha_y_turno(self):
        resultados = self.modelo.buscar({
            "estado": "ACTIVO",
            "fecha_inicio": "05-01-2026",
            "fecha_fin": "07-01-2026",
            "turno": "NOCHE",
        })
        edwin = next(item for item in resultados if item["dni"] == "41079893")
        self.assertEqual(edwin["disponibilidad"], "DISPONIBLE")
        resultados = self.modelo.buscar({
            "estado": "ACTIVO",
            "fecha_inicio": "05-01-2026",
            "fecha_fin": "07-01-2026",
            "turno": "DÍA",
        })
        edwin = next(item for item in resultados if item["dni"] == "41079893")
        self.assertEqual(edwin["disponibilidad"], "CONFLICTO")

    def test_personal_sin_historial(self):
        resultados = self.modelo.buscar({"estado": "ACTIVO", "solo_sin_historial": True})
        self.assertEqual(len(resultados), 1)
        self.assertEqual(resultados[0]["dni"], "70000003")

    def test_evidencias_y_exportaciones(self):
        resultados = self.modelo.buscar({"cliente": "Chinalco", "estado": "ACTIVO"})
        evidencias = self.modelo.obtener_evidencias_multiples(
            [item["id_colaborador"] for item in resultados],
            {"cliente": "Chinalco"},
        )
        self.assertEqual(len(evidencias), 2)
        ruta_consulta = Path(self.temporal.name) / "consulta.xlsx"
        ruta_bolsa = Path(self.temporal.name) / "bolsa.xlsx"
        generar_consulta_operativa_excel(resultados, {"cliente": "Chinalco"}, evidencias, ruta_consulta)
        generar_bolsa_planificador_excel(resultados, ruta_bolsa)
        self.assertTrue(ruta_consulta.exists())
        self.assertTrue(ruta_bolsa.exists())


if __name__ == "__main__":
    unittest.main()
