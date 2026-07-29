import sqlite3
import tempfile
import unittest
from pathlib import Path

from models.ranking import Ranking
from reports.ranking_tecnico_excel import generar_ranking_tecnico_excel


SCHEMA = """
CREATE TABLE Colaborador(
    idColaborador INTEGER PRIMARY KEY,
    dni TEXT NOT NULL UNIQUE,
    nombres TEXT NOT NULL,
    apellidoPaterno TEXT NOT NULL,
    apellidoMaterno TEXT,
    estado TEXT NOT NULL DEFAULT 'ACTIVO'
);
CREATE TABLE Cliente(
    idCliente INTEGER PRIMARY KEY,
    codigo TEXT,
    nombre TEXT NOT NULL
);
CREATE TABLE UnidadMinera(
    idUnidad INTEGER PRIMARY KEY,
    idCliente INTEGER NOT NULL,
    codigo TEXT,
    nombre TEXT NOT NULL
);
CREATE TABLE Contrato(
    idContrato INTEGER PRIMARY KEY,
    idCliente INTEGER NOT NULL,
    codigo TEXT,
    nombre TEXT NOT NULL
);
CREATE TABLE Proyecto(
    idProyecto INTEGER PRIMARY KEY,
    idContrato INTEGER NOT NULL,
    idUnidad INTEGER NOT NULL,
    codigoProyecto TEXT,
    nombre TEXT NOT NULL
);
CREATE TABLE Especialidad(
    idEspecialidad INTEGER PRIMARY KEY,
    codigo TEXT,
    nombre TEXT NOT NULL
);
CREATE TABLE Cargo(
    idCargo INTEGER PRIMARY KEY,
    idEspecialidad INTEGER NOT NULL,
    codigo TEXT,
    nombre TEXT NOT NULL
);
CREATE TABLE ParticipacionProyecto(
    idParticipacion INTEGER PRIMARY KEY,
    idColaborador INTEGER NOT NULL,
    idProyecto INTEGER NOT NULL,
    idCargo INTEGER NOT NULL,
    fechaInicio TEXT NOT NULL,
    fechaFin TEXT,
    diasTrabajados INTEGER,
    turno TEXT,
    supervisor TEXT,
    observaciones TEXT,
    desempeno TEXT
);
"""


class RankingTecnicoTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "ranking.db"
        conexion = sqlite3.connect(self.db)
        conexion.executescript(SCHEMA)
        conexion.executemany(
            "INSERT INTO Colaborador VALUES (?, ?, ?, ?, ?, ?)",
            [
                (1, "41079893", "Edwin", "Chavez", "Benavides", "ACTIVO"),
                (2, "40000002", "Luis", "Ramos", "Pérez", "ACTIVO"),
                (3, "40000003", "Ana", "Torres", "Díaz", "ACTIVO"),
            ],
        )
        conexion.execute("INSERT INTO Cliente VALUES (1, 'CHI', 'Chinalco')")
        conexion.execute("INSERT INTO UnidadMinera VALUES (1, 1, 'TOR', 'Toromocho')")
        conexion.execute("INSERT INTO Contrato VALUES (1, 1, 'CT-01', 'Mantenimiento')")
        conexion.execute("INSERT INTO Proyecto VALUES (1, 1, 1, 'PR-01', 'Cambio de liners Molino SAG')")
        conexion.executemany(
            "INSERT INTO Especialidad VALUES (?, ?, ?)",
            [(1, "MEC", "Mecánica"), (2, "SOL", "Soldadura")],
        )
        conexion.executemany(
            "INSERT INTO Cargo VALUES (?, ?, ?, ?)",
            [(1, 1, "TM", "Técnico Mecánico"), (2, 2, "SO", "Soldador")],
        )
        participaciones = []
        for indice in range(1, 9):
            participaciones.append(
                (
                    indice,
                    1,
                    1,
                    1,
                    f"2025-01-{indice:02d}",
                    f"2025-01-{indice:02d}",
                    10,
                    "DÍA",
                    "Roger Gello",
                    "Cambio de liners y alineamiento de molino SAG",
                    "18",
                )
            )
        participaciones.extend(
            [
                (20, 2, 1, 2, "2025-02-01", "2025-02-05", 5, "DÍA", "Otro", "Soldadura general", "15"),
                (21, 3, 1, 1, "2025-03-01", "2025-03-02", 2, "DÍA", "Otro", "Apoyo mecánico", "12"),
            ]
        )
        conexion.executemany(
            """
            INSERT INTO ParticipacionProyecto
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            participaciones,
        )
        conexion.commit()
        conexion.close()

        self.modelo = Ranking()
        self.modelo.consulta.bd.bd = self.db

    def tearDown(self):
        self.temp.cleanup()

    def test_ranking_general_usa_apellidos_y_nombres(self):
        resultados = self.modelo.generar({"limite": 10, "orden": "INDICE"})
        self.assertEqual(resultados[0]["dni"], "41079893")
        self.assertEqual(resultados[0]["colaborador"], "Chavez Benavides Edwin")
        self.assertEqual(resultados[0]["categoria"], "T1")

    def test_ranking_contextual_prioriza_cargo_y_cliente(self):
        resultados = self.modelo.generar(
            {
                "cliente": "Chinalco",
                "cargo": "Técnico Mecánico",
                "especialidad": "Mecánica",
                "texto": "Molino SAG liners",
                "nivel_minimo": "T2",
                "limite": 10,
                "orden": "COMPATIBILIDAD",
            }
        )
        self.assertTrue(resultados)
        self.assertEqual(resultados[0]["dni"], "41079893")
        self.assertGreaterEqual(resultados[0]["compatibilidad"], 70)
        self.assertTrue(resultados[0]["cumple_nivel"])

    def test_nivel_minimo_excluye_categoria_inferior(self):
        resultados = self.modelo.generar({"nivel_minimo": "T2", "limite": 10})
        self.assertEqual([item["dni"] for item in resultados], ["41079893"])

    def test_resumen_y_exportacion(self):
        resultados = self.modelo.generar({"limite": 10})
        resumen = self.modelo.resumen(resultados)
        self.assertEqual(resumen["evaluados"], 3)
        evidencias = self.modelo.obtener_evidencias_multiples(
            [item["id_colaborador"] for item in resultados]
        )
        salida = Path(self.temp.name) / "ranking.xlsx"
        generar_ranking_tecnico_excel(resultados, {"limite": 10}, evidencias, salida)
        self.assertTrue(salida.exists())
        self.assertGreater(salida.stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
