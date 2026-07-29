import sqlite3
import tempfile
import unittest
from pathlib import Path

from models.equipo import Equipo
from models.actividad_tecnica import ActividadTecnica
from models.historial_tecnico import HistorialTecnico
from models.conexion import Conexion


class TestCatalogoTecnico(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.db = Path(self.tempdir.name) / "test.db"
        conexion = sqlite3.connect(self.db)
        conexion.executescript(
            """
            CREATE TABLE Colaborador(
                idColaborador INTEGER PRIMARY KEY,
                dni TEXT,
                nombres TEXT,
                apellidoPaterno TEXT
            );
            CREATE TABLE Proyecto(
                idProyecto INTEGER PRIMARY KEY,
                nombre TEXT
            );
            CREATE TABLE Cargo(
                idCargo INTEGER PRIMARY KEY,
                nombre TEXT
            );
            CREATE TABLE ParticipacionProyecto(
                idParticipacion INTEGER PRIMARY KEY AUTOINCREMENT,
                idColaborador INTEGER NOT NULL,
                idProyecto INTEGER NOT NULL,
                idCargo INTEGER NOT NULL,
                fechaInicio TEXT NOT NULL
            );
            INSERT INTO Colaborador VALUES (1, '12345678', 'Edwin', 'Chavez');
            INSERT INTO Proyecto VALUES (1, 'PDP Toromocho');
            INSERT INTO Cargo VALUES (1, 'Soldador');
            INSERT INTO ParticipacionProyecto(
                idColaborador, idProyecto, idCargo, fechaInicio
            ) VALUES (1, 1, 1, '2026-07-01');
            """
        )
        conexion.commit()
        conexion.close()

        self.equipos = Equipo.__new__(Equipo)
        self.equipos.bd = Conexion()
        self.equipos.bd.bd = self.db
        self.equipos.asegurar_estructura()

        self.actividades = ActividadTecnica.__new__(ActividadTecnica)
        self.actividades.bd = Conexion()
        self.actividades.bd.bd = self.db
        self.actividades.asegurar_estructura()

        self.historial = HistorialTecnico.__new__(HistorialTecnico)
        self.historial.bd = Conexion()
        self.historial.bd.bd = self.db
        self.historial.asegurar_estructura()

    def tearDown(self):
        self.tempdir.cleanup()

    def test_crud_catalogos(self):
        id_equipo = self.equipos.registrar(
            "MOL-SAG-01",
            "Molino SAG 01",
            "Molino SAG",
            "Metso",
            "36 x 17",
            "Equipo de molienda",
        )
        id_actividad = self.actividades.registrar(
            "CAM-LINERS",
            "Cambio de revestimientos",
            "Mantenimiento mecánico",
            "ALTA",
            "Retiro y montaje de liners",
        )
        self.assertGreater(id_equipo, 0)
        self.assertGreater(id_actividad, 0)
        self.assertEqual(self.equipos.obtener_por_id(id_equipo)[2], "Molino SAG 01")
        self.assertEqual(
            self.actividades.obtener_por_id(id_actividad)[2],
            "Cambio de revestimientos",
        )

    def test_detalle_tecnico(self):
        id_equipo = self.equipos.registrar(
            "BOM-001", "Bomba Warman 01", "Bomba", "Warman", "8/6", ""
        )
        id_actividad = self.actividades.registrar(
            "OVERHAUL", "Overhaul de bomba", "Mantenimiento", "MEDIA", ""
        )
        id_historial = self.historial.registrar(
            1,
            id_actividad,
            id_equipo,
            "2026-07-02",
            "12",
            "Técnico mecánico",
            "Completado",
            "Sin observaciones",
        )
        filas = self.historial.listar_por_participacion(1)
        self.assertEqual(len(filas), 1)
        self.assertEqual(filas[0][4], "Overhaul de bomba")
        self.assertEqual(filas[0][7], "Bomba Warman 01")
        self.assertEqual(self.historial.resumen_participacion(1)[0], 1)
        self.historial.eliminar(id_historial)
        self.assertEqual(len(self.historial.listar_por_participacion(1)), 0)

    def test_validaciones(self):
        with self.assertRaises(ValueError):
            self.equipos.registrar("", "Equipo", "", "", "", "")
        with self.assertRaises(ValueError):
            self.actividades.registrar("ACT", "", "", "ALTA", "")


if __name__ == "__main__":
    unittest.main()
